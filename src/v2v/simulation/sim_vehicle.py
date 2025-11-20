from __future__ import annotations

import random

import numpy as np
import pygame
import simpy

from ..networking.vehicle import Vehicle


class SimVehicle:
    def __init__(
            self,
            radius: int = 10,
            color=(255, 255, 255)
    ):
        self.radius = radius
        self.color = color
        self.vehicle = Vehicle()

    def run(self, env: simpy.Environment, motion_dt: float = 1 / 120):
        while True:
            self.move(motion_dt)
            yield env.timeout(motion_dt)

    def randomize(self, screen_width, screen_height, speed):
        position = np.array(
            [random.randint(self.radius, screen_width - self.radius),
             random.randint(self.radius, screen_height - self.radius)],
            dtype=float
        )
        speed = random.gauss(speed, speed * 0.2)
        self.vehicle.speed = max(0.1, speed)
        angle = random.uniform(0, 2 * np.pi)
        direction = np.array([np.cos(angle), np.sin(angle)], dtype=float)
        direction /= np.linalg.norm(direction)

        side = random.choice(['top', 'bottom', 'left', 'right'])
        if side == 'top':
            position[1] = -self.radius
            direction[1] = abs(direction[1])
        elif side == 'bottom':
            position[1] = screen_height + self.radius
            direction[1] = -abs(direction[1])
        elif side == 'left':
            position[0] = -self.radius
            direction[0] = abs(direction[0])
        else:
            position[0] = screen_width + self.radius
            direction[0] = -abs(direction[0])

        self.vehicle.position = position
        self.vehicle.direction = direction

    def move(self, dt: float):
        """Advance position along current direction at current speed."""
        self.vehicle.position = self.vehicle.position + self.vehicle.direction * self.vehicle.speed * dt

    def snapshot_state(self) -> dict:
        """Expose state for networking (used when crafting BSMs)."""
        return {
            "position": self.vehicle.position,
            "direction": self.vehicle.direction,
            "speed": self.vehicle.speed,
        }

    def is_out_of_bounds(self, screen_width, screen_height):
        x, y = self.vehicle.position
        return (
                x < -self.radius
                or x > screen_width + self.radius
                or y < -self.radius
                or y > screen_height + self.radius
        )

    def draw(self, screen):
        center = (int(self.vehicle.position[0]), int(self.vehicle.position[1]))
        pygame.draw.circle(screen, self.color, center, self.radius)
