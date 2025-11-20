from __future__ import annotations

import time
import uuid
from dataclasses import dataclass
from typing import Callable, Optional, Protocol


class NodeTransceiver(Protocol):
    """Interface for whatever transport (simulated or hardware) moves packets."""
    def broadcast(self, sender: "Vehicle", msg: str) -> None:
        ...

    def unicast(self, node: "Vehicle", receiver_uuid: uuid.UUID, msg: str) -> None:
        ...


@dataclass
class NullTransceiver(NodeTransceiver):
    """No-op implementation used until the simulator or hardware binds hooks."""

    def broadcast(self, sender: "Vehicle", msg: str) -> None:  # pragma: no cover - trivial
        return

    def unicast(self, sender: "Vehicle", receiver_uuid: uuid.UUID, msg: str) -> None:  # pragma: no cover - trivial
        return


class Vehicle:
    def __init__(self, transceiver: Optional[NodeTransceiver] = None):
        self.UUID = str(uuid.uuid4())
        self.position = (0, 0)
        self.direction = (0, 0)
        self.speed = 0
        self.queue = []
        self._transceiver: NodeTransceiver = transceiver or NullTransceiver()
        self._state_provider: Optional[Callable[[], dict]] = None

    def attach_transceiver(self, transceiver: Optional[NodeTransceiver]) -> None:
        """Allows the simulator (or hardware) to provide the interface."""
        self._transceiver = transceiver or NullTransceiver()

    def set_state_provider(self, provider: Callable[[], dict]) -> None:
        """Injects a callable returning state for networking (position, speed, direction)."""
        self._state_provider = provider

    def broadcast(self, msg):
        """Send a message to all neighbors via the attached transceiver."""
        self._transceiver.broadcast(self, msg)

    def unicast(self, to, msg):
        """Send a message to a single neighbor via the attached transceiver."""
        self._transceiver.unicast(self, to, msg)

    def receive(self, packet):
        self.queue.append(packet)

    def drain_queue(self):
        """Pop all pending packets and return them in arrival order."""
        packets = list(self.queue)
        self.queue.clear()
        return packets

    def run(self, env: Optional["simpy.Environment"] = None):
        """Protocol loop: handle inbound packets and emit periodic BSMs."""
        bsm_interval = 0.1  # seconds
        next_bsm_time = time.time() if env is None else env.now
        while True:
            for packet in self.drain_queue():
                # Handle incoming packets
                #print(f"Vehicle {self.UUID} received packet: {packet.message}")
                pass

            now = time.time() if env is None else env.now
            if now >= next_bsm_time:
                self.broadcast(self._make_bsm())
                next_bsm_time += bsm_interval
            # Yield a small timeout to keep simpy scheduler happy
            if env is not None:
                yield env.timeout(0.001)

    def _make_bsm(self) -> str:
        """Compose a Basic Safety Message from the current state."""
        state = self._state_provider()
        pos = state.get("position", (0, 0))
        speed = state.get("speed", 0)
        direction = state.get("direction", (0, 0))
        return (
            f"BSM pos=({pos[0]:.2f},{pos[1]:.2f}) "
            f"speed={speed:.2f} dir=({direction[0]:.2f},{direction[1]:.2f})"
        )
