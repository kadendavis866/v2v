from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Dict

import numpy as np
import pygame
import simpy

from ..networking.vehicle import Vehicle, NodeTransceiver
from ..networking.packet import Packet


class _SimulationTransceiver(NodeTransceiver):
    """Transceiver that enqueues packets into SimNetwork's SimPy queue."""
    def __init__(self, enqueue_cb):
        self._enqueue = enqueue_cb

    def broadcast(self, sender: Vehicle, msg: str) -> None:
        self._enqueue(Packet(sender.UUID, None, msg))

    def unicast(self, sender: Vehicle, receiver_uuid, msg: str) -> None:
        self._enqueue(Packet(sender.UUID, receiver_uuid, msg))


@dataclass
class _LinkVisual:
    sender: Vehicle
    receiver: Vehicle
    packet_type: str
    ttl: int


class SimNetwork:
    """SimPy-backed V2V medium that models latency, jitter, loss, and range limits."""
    def __init__(
        self,
        env: simpy.Environment,
        signal_length,
        *,
        loss_rate: float = 0.05,
        base_latency_ms: float = 2.0,
        jitter_ms: float = 3.0,
        link_persistence_ticks: int = 5,
    ):
        self.env = env
        self.nodes: Dict[str, Vehicle] = {}
        self.signal_length = signal_length
        self.loss_rate = max(0.0, min(1.0, loss_rate))
        self.base_latency = max(0.0, base_latency_ms) / 1000.0
        self.jitter = max(0.0, jitter_ms) / 1000.0
        self.links: list[_LinkVisual] = []
        self.link_persistence_ticks = max(1, link_persistence_ticks)
        self._transceiver = _SimulationTransceiver(self._enqueue_packet)
        self._queue: simpy.Store[Packet] = simpy.Store(env)
        self.env.process(self._dispatch_loop())

    def add_node(self, node: Vehicle):
        """Register a node with the simulated medium and bind the shared transceiver."""
        node.attach_transceiver(self._transceiver)
        self.nodes[node.UUID] = node

    def remove_node(self, uuid):
        """Unregister a node and drop link visuals that referenced it."""
        node = self.nodes.pop(uuid, None)
        if node:
            node.attach_transceiver(None)
            self.clear_links_for(uuid)
        return node

    def _enqueue_packet(self, packet: Packet) -> None:
        if random.random() < self.loss_rate:
            return
        self._queue.put(packet)

    def _dispatch_loop(self):
        """SimPy process: dequeue, apply latency/jitter, then deliver packets."""
        while True:
            packet: Packet = yield self._queue.get()
            latency = self.base_latency + random.uniform(0.0, self.jitter)
            yield self.env.timeout(latency)
            self._deliver(packet)

    def _deliver(self, packet: Packet) -> None:
        sender = self.nodes.get(packet.sender_uuid)
        if sender is None:
            return
        # Broadcast
        if packet.receiver_uuid is None:
            for uuid, node in self.nodes.items():
                if uuid != packet.sender_uuid:
                    self._send_packet(packet, sender, node, "broadcast")
        # Unicast
        else:
            receiver = self.nodes.get(packet.receiver_uuid)
            if receiver is not None:
                self._send_packet(packet, sender, receiver, "unicast")

    def _send_packet(self, packet: Packet, sender: Vehicle, dst_node: Vehicle, packet_type: str):
        """Deliver packet if within range and record a short-lived visual link."""
        distance = np.linalg.norm(np.array(sender.position) - np.array(dst_node.position))
        if distance < self.signal_length:
            dst_node.receive(packet)
            self.links.append(_LinkVisual(sender, dst_node, packet_type, self.link_persistence_ticks))

    def clear_links_for(self, uuid: str) -> None:
        """Drop visuals that involve a node being teleported/removed."""
        self.links = [
            link for link in self.links
            if link.sender.UUID != uuid and link.receiver.UUID != uuid
        ]

    def draw_links(self, screen):
        """Render transient link lines for recently delivered packets."""
        remaining: list[_LinkVisual] = []
        for link in self.links:
            color = (0, 255, 0) if link.packet_type == "broadcast" else (0, 0, 255)
            start = (int(link.sender.position[0]), int(link.sender.position[1]))
            end = (int(link.receiver.position[0]), int(link.receiver.position[1]))
            pygame.draw.line(screen, color, start, end, 1)
            link.ttl -= 1
            if link.ttl > 0:
                remaining.append(link)
        self.links = remaining
