import pygame
import simpy
from simpy.core import EmptySchedule

from .sim_network import SimNetwork
from .sim_vehicle import SimVehicle


class Simulator:
    num_vehicles = 30 # recommended: 20-50 for performance, <10 for debugging
    avg_vehicle_speed = 100  # pixels per second
    signal_length = 300 # max distance for V2V communication in pixels
    vehicle_movement_hz = 120 # how often vehicle positions update per second
    link_persistence_ticks = 6  # number of ticks to show link visuals
    fps = 60 # rendering frames per second
    speed_multiplier = 1.0  # increase to >1 for faster than real-time sim advancement

    def __init__(self, screen_width=800, screen_height=600):
        self.screen_width = screen_width
        self.screen_height = screen_height
        pygame.init()
        self.screen = pygame.display.set_mode((self.screen_width, self.screen_height))
        pygame.display.set_caption("V2V Simulator")
        self.clock = pygame.time.Clock()
        self.env = simpy.Environment()
        self.sim_network = SimNetwork(
            self.env,
            self.signal_length,
            loss_rate=0.05,
            base_latency_ms=2.0,
            jitter_ms=3.0,
            link_persistence_ticks=self.link_persistence_ticks,
        )
        self.sim_vehicles = [SimVehicle() for _ in range(self.num_vehicles)]
        for sim_vehicle in self.sim_vehicles:
            # Randomize initial position, direction, and speed
            sim_vehicle.randomize(self.screen_width, self.screen_height, self.avg_vehicle_speed)
            # Register vehicle with the simulation network
            self.sim_network.add_node(sim_vehicle.vehicle)
            sim_vehicle.vehicle.set_state_provider(sim_vehicle.snapshot_state)
            # Start vehicle logic and movement processes
            self.env.process(sim_vehicle.run(self.env, motion_dt=1 / self.vehicle_movement_hz))
            self.env.process(sim_vehicle.vehicle.run(self.env))

    def run(self):
        """Event loop: handle input, advance the SimPy clock, then render a frame."""
        running = True
        paused = False
        sim_time = 0.0
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_SPACE:
                        paused = not paused
            real_dt = self.clock.tick(self.fps) / 1000.0
            if paused:
                continue

            # Advance simulation time to match real time scaled by speed_multiplier
            target_sim_time = sim_time + real_dt * self.speed_multiplier
            while self.env.now < target_sim_time:
                try:
                    self.env.step()
                except EmptySchedule:
                    break
            sim_time = self.env.now

            self._draw_frame()
        pygame.quit()

    def _draw_frame(self):
        """Clear screen, draw vehicles + transient link visuals, respawn off-screen vehicles."""
        self.screen.fill((0, 0, 0))
        for vehicle in self.sim_vehicles:
            vehicle.draw(self.screen)
            if vehicle.is_out_of_bounds(self.screen_width, self.screen_height):
                self.sim_network.clear_links_for(vehicle.vehicle.UUID)
                vehicle.randomize(self.screen_width, self.screen_height, self.avg_vehicle_speed)
        self.sim_network.draw_links(self.screen)
        pygame.display.flip()


if __name__ == "__main__":
    Simulator().run()
