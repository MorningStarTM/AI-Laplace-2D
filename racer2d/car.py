"""Top-down car with a kinematic-bicycle-model physics core.

This is the standard model real arcade racers (and self-driving research
stacks) use for a top-down car: the heading change each tick is derived from
an actual front-wheel steering angle and the car's wheelbase, scaled by
current speed - not an arbitrary fixed "rotation speed". That single change
is what gets rid of the old model's glitches: it makes braking/reversing and
steering fall out of real geometry instead of ad hoc per-case hacks, so
there's no path left for the car to ever move opposite to its own velocity
sign (the old "lurches backward when you press forward" bug).
"""
import math

import pygame


class Car:
    """(x, y) is always the car's CENTER, matching track centerline points."""

    MAX_SPEED = 5.2
    MAX_REVERSE_SPEED = 3.5

    ENGINE_ACCEL = 0.40      # speeding up under throttle
    BRAKE_DECEL = 0.65       # slowing down when throttle opposes current motion
    REVERSE_ACCEL = 0.28     # speeding up in reverse once stopped
    COAST_DECEL = 0.10       # rolling/engine resistance with no throttle at all

    WHEELBASE = 18.0         # px between front/rear axle - sets turn tightness
    MAX_STEER_DEG = 18.0     # max front-wheel angle
    MIN_SPEED_TO_STEER = 0.02

    def __init__(self, img_path, start_pos, start_angle=0.0):
        self.img = pygame.image.load(img_path).convert_alpha()
        self.start_pos = tuple(start_pos)
        self.start_angle = start_angle
        self.reset()

    def reset(self):
        self.x, self.y = self.start_pos
        self.angle = self.start_angle
        self.speed = 0.0

    @property
    def vel(self):
        """Backwards-compatible alias some callers/logging use."""
        return self.speed

    def step(self, throttle: float, steering: float):
        """Advance physics by one tick. throttle/steering are in [-1, 1]."""
        throttle = max(-1.0, min(1.0, throttle))
        steering = max(-1.0, min(1.0, steering))

        if throttle > 1e-3:
            if self.speed < 0:
                self.speed += self.BRAKE_DECEL * throttle          # braking out of reverse
            else:
                self.speed += self.ENGINE_ACCEL * throttle         # accelerating forward
        elif throttle < -1e-3:
            if self.speed > 0:
                self.speed += self.BRAKE_DECEL * throttle          # braking out of forward motion
            else:
                self.speed += self.REVERSE_ACCEL * throttle        # accelerating backward
        else:
            if self.speed > 0:
                self.speed = max(0.0, self.speed - self.COAST_DECEL)
            elif self.speed < 0:
                self.speed = min(0.0, self.speed + self.COAST_DECEL)

        self.speed = max(-self.MAX_REVERSE_SPEED, min(self.MAX_SPEED, self.speed))

        # Kinematic bicycle model: yaw rate = (speed / wheelbase) * tan(steer angle).
        # Turning scales with speed (no spinning in place) and naturally reverses
        # direction when speed is negative, matching how a car actually steers
        # in reverse - no manual sign-flipping needed.
        if abs(self.speed) > self.MIN_SPEED_TO_STEER:
            steer_rad = math.radians(steering * self.MAX_STEER_DEG)
            yaw_rate_deg = math.degrees((self.speed / self.WHEELBASE) * math.tan(steer_rad))
            self.angle -= yaw_rate_deg

        radians = math.radians(self.angle)
        self.x -= math.sin(radians) * self.speed
        self.y -= math.cos(radians) * self.speed

    def bounce(self):
        """Call after a step() that ended up overlapping a wall: the caller
        is expected to have already restored (x, y) to the last safe spot
        (see play.py) so the car can never end up embedded in a wall - only
        damping the velocity here, with no position change, means a slow
        crawl into a wall can't "stick": the car is always left exactly on
        the last valid tile with a speed that pushes it away next tick."""
        self.speed = -self.speed * 0.5

    def get_mask_and_topleft(self):
        rotated = pygame.transform.rotate(self.img, self.angle)
        rect = rotated.get_rect(center=(self.x, self.y))
        mask = pygame.mask.from_surface(rotated)
        return mask, rect.topleft

    def draw(self, surface, camera_x=0.0, camera_y=0.0):
        rotated = pygame.transform.rotate(self.img, self.angle)
        rect = rotated.get_rect(center=(self.x - camera_x, self.y - camera_y))
        surface.blit(rotated, rect.topleft)

    def get_position(self):
        return self.x, self.y
