"""Loads a generated map (background + collision mask + gates) and exposes
pixel-accurate collision / checkpoint / finish-line checks."""
import json
import os

import pygame

MAPS_DIR = os.path.join(os.path.dirname(__file__), "maps")


class Track:
    def __init__(self, map_id):
        self.map_id = map_id
        map_dir = os.path.join(MAPS_DIR, map_id)

        with open(os.path.join(map_dir, "config.json")) as f:
            self.config = json.load(f)

        self.background = pygame.image.load(os.path.join(map_dir, "background.png")).convert()
        self.width, self.height = self.background.get_size()
        self.screen_rect = pygame.Rect(0, 0, self.width, self.height)

        border_img = pygame.image.load(os.path.join(map_dir, "border_mask.png")).convert_alpha()
        self.wall_mask = pygame.mask.from_surface(border_img)

        self.checkpoints = [tuple(c) for c in self.config["checkpoints"]]
        self.finish_line = tuple(self.config["finish_line"])

    @property
    def name(self):
        return self.config.get("name", self.map_id)

    @property
    def start_pos(self):
        return tuple(self.config["start_pos"])

    @property
    def start_angle(self):
        return float(self.config.get("start_angle", 0.0))

    def draw(self, surface, camera_x=0, camera_y=0):
        surface.blit(self.background, (-camera_x, -camera_y))

    def is_crashed(self, car):
        car_mask, topleft = car.get_mask_and_topleft()
        car_rect = pygame.Rect(topleft, car_mask.get_size())
        if not self.screen_rect.contains(car_rect):
            return True
        return self.wall_mask.overlap(car_mask, topleft) is not None

    @staticmethod
    def _hit(pos, gate):
        gx, gy, gr = gate
        return (pos[0] - gx) ** 2 + (pos[1] - gy) ** 2 <= gr ** 2

    def checkpoint_hit(self, car, idx):
        return self._hit(car.get_position(), self.checkpoints[idx])

    def finish_hit(self, car):
        return self._hit(car.get_position(), self.finish_line)
