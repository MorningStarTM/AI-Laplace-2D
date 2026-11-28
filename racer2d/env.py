"""Gymnasium-compatible environment wrapping the 2D racer simulation.

Observation: the rendered RGB frame the car "sees" (uint8, HxWx3) - the same
camera-following viewport the human game draws. Action: continuous
``[steer, throttle]``, each in [-1, 1].

This mirrors the human game's free-play design: hitting a wall/obstacle is a
soft bounce (see racer2d.sim.step_and_resolve), not a terminal state, so
``terminated`` is always False - there's no "game over" to learn around.
``truncated`` fires once ``max_steps`` is reached, if set.

Reward is a 0.0 stub: this project's primary use case is behavior cloning
from logged human play (see racer2d.logger), not reinforcement learning.
Everything a reward function would need - off-track/collision, checkpoint
index, lap count, speed, pose - is already in ``info`` each step, so a real
reward can be layered on top later (e.g. a wrapper) without changing the
env's observation/action shape.
"""
import os

import numpy as np
import pygame
from gymnasium import Env, spaces

from .car import Car
from .track import Track
from .maps_registry import list_maps
from .sim import camera_offset, step_and_resolve, advance_progress

WIDTH, HEIGHT = 1280, 800
CAR_IMG = os.path.join(os.path.dirname(__file__), "assets", "car.png")
DEFAULT_MAP = "map1_oval"


def available_maps():
    """Map ids usable as ``map_id=`` (or ``reset(options={"map_id": ...})``)."""
    return [m["id"] for m in list_maps()]


class RacerEnv(Env):
    metadata = {"render_modes": ["human", "rgb_array"], "render_fps": 60}

    def __init__(self, map_id=DEFAULT_MAP, render_mode=None, max_steps=None):
        super().__init__()
        if render_mode not in (None, *self.metadata["render_modes"]):
            raise ValueError(f"Unsupported render_mode: {render_mode!r}")
        self.map_id = map_id
        self.render_mode = render_mode
        self.max_steps = max_steps

        # SDL needs a video driver before any surface/image can be created.
        # "dummy" renders nothing to a screen (fast, works on headless CI/
        # training boxes) but still fully supports the rest of pygame -
        # set it up front, before pygame.init(), unless the caller wants an
        # actual visible window or has already configured pygame themselves.
        if not pygame.get_init():
            if render_mode != "human":
                os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
            pygame.init()

        if render_mode == "human":
            self._screen = pygame.display.set_mode((WIDTH, HEIGHT))
            pygame.display.set_caption("Racer2D")
        else:
            # A display surface must exist before other surfaces can be
            # created, even under the dummy driver where nothing is shown.
            self._screen = pygame.display.set_mode((WIDTH, HEIGHT))

        self._frame_surface = pygame.Surface((WIDTH, HEIGHT))

        # action = [steer, throttle], matching the column order already used
        # by racer2d.logger's logged CSVs.
        self.action_space = spaces.Box(low=-1.0, high=1.0, shape=(2,), dtype=np.float32)
        self.observation_space = spaces.Box(low=0, high=255, shape=(HEIGHT, WIDTH, 3), dtype=np.uint8)

        self.track = None
        self.car = None
        self._next_checkpoint = 0
        self._laps_completed = 0
        self._steps = 0

    def reset(self, *, seed=None, options=None):
        super().reset(seed=seed)
        map_id = (options or {}).get("map_id", self.map_id)
        self.track = Track(map_id)
        self.car = Car(CAR_IMG, self.track.start_pos, self.track.start_angle)
        self._next_checkpoint = 0
        self._laps_completed = 0
        self._steps = 0

        obs = self._render_obs()
        info = self._info(crashed=False)
        if self.render_mode == "human":
            self.render()
        return obs, info

    def step(self, action):
        if self.track is None:
            raise RuntimeError("Call reset() before step().")
        steer = float(np.clip(action[0], -1.0, 1.0))
        throttle = float(np.clip(action[1], -1.0, 1.0))

        crashed = step_and_resolve(self.car, self.track, steer, throttle)
        if not crashed:
            self._next_checkpoint, self._laps_completed = advance_progress(
                self.track, self.car, self._next_checkpoint, self._laps_completed
            )
        self._steps += 1

        obs = self._render_obs()
        reward = 0.0
        terminated = False
        truncated = self.max_steps is not None and self._steps >= self.max_steps
        info = self._info(crashed=crashed)
        if self.render_mode == "human":
            self.render()
        return obs, reward, terminated, truncated, info

    def _render_obs(self):
        cam_x, cam_y = camera_offset(
            self.car.x, self.car.y, self.track.width, self.track.height, WIDTH, HEIGHT
        )
        self.track.draw(self._frame_surface, cam_x, cam_y)
        self.car.draw(self._frame_surface, cam_x, cam_y)
        # pygame surfaces are (width, height, 3); transpose to the
        # conventional (height, width, 3) image-array layout.
        arr = pygame.surfarray.array3d(self._frame_surface)
        return np.transpose(arr, (1, 0, 2))

    def _info(self, crashed):
        return {
            "map_id": self.track.map_id,
            "pos": self.car.get_position(),
            "angle": self.car.angle,
            "speed": self.car.vel,
            "checkpoint_idx": self._next_checkpoint,
            "laps_completed": self._laps_completed,
            "off_track": crashed,
        }

    def render(self):
        if self.render_mode == "human":
            self._screen.blit(self._frame_surface, (0, 0))
            pygame.display.flip()
            return None
        if self.render_mode == "rgb_array":
            return self._render_obs()
        return None

    def close(self):
        pygame.quit()
