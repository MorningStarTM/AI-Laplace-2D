"""Per-episode frame + action logging for behavior-cloning / imitation datasets."""
import csv
import os
import time
import uuid

import pygame

# Must NOT be derived from __file__: once this package is pip-installed,
# __file__ points into site-packages, which is the wrong place to write user
# data (often not even writable). Default to ./data in the caller's current
# directory instead - same convention most CLI tools use - overridable via
# RACER2D_DATA_DIR for scripts/notebooks that want a fixed location.
DATA_DIR = os.environ.get("RACER2D_DATA_DIR") or os.path.join(os.getcwd(), "data")

FRAME_COLUMNS = [
    "frame_idx", "timestamp", "steer", "throttle",
    "pos_x", "pos_y", "angle", "speed", "checkpoint_idx", "lap_progress", "off_track", "lap",
]

INDEX_COLUMNS = [
    "episode_id", "map_id", "created_at", "num_frames", "outcome", "duration_s", "laps_completed",
]


class EpisodeLogger:
    def __init__(self, map_id, num_checkpoints, data_dir=None):
        self.map_id = map_id
        self.num_checkpoints = max(num_checkpoints, 1)
        self.data_dir = data_dir or DATA_DIR
        self.episode_id = time.strftime("%Y%m%d_%H%M%S_") + uuid.uuid4().hex[:6]
        self.episode_dir = os.path.join(self.data_dir, map_id, self.episode_id)
        os.makedirs(self.episode_dir, exist_ok=True)

        self.actions_path = os.path.join(self.episode_dir, "actions.csv")
        self._actions_file = open(self.actions_path, "w", newline="")
        self._writer = csv.writer(self._actions_file)
        self._writer.writerow(FRAME_COLUMNS)

        self.frame_idx = 0
        self.laps_completed = 0
        self.start_time = time.time()

    def log_frame(self, surface, steer, throttle, pos, angle, speed, checkpoint_idx, off_track, laps_completed):
        frame_path = os.path.join(self.episode_dir, f"frame_{self.frame_idx:06d}.png")
        pygame.image.save(surface, frame_path)

        lap_progress = checkpoint_idx / self.num_checkpoints
        self._writer.writerow([
            self.frame_idx, round(time.time() - self.start_time, 3),
            round(steer, 4), round(throttle, 4),
            round(pos[0], 2), round(pos[1], 2), round(angle, 2), round(speed, 3),
            checkpoint_idx, round(lap_progress, 4), int(off_track), laps_completed,
        ])
        self.frame_idx += 1
        self.laps_completed = laps_completed

    def close(self, outcome):
        self._actions_file.close()
        os.makedirs(self.data_dir, exist_ok=True)
        index_path = os.path.join(self.data_dir, "episodes_index.csv")
        is_new = not os.path.isfile(index_path)
        with open(index_path, "a", newline="") as f:
            writer = csv.writer(f)
            if is_new:
                writer.writerow(INDEX_COLUMNS)
            writer.writerow([
                self.episode_id, self.map_id,
                time.strftime("%Y-%m-%d %H:%M:%S"),
                self.frame_idx, outcome,
                round(time.time() - self.start_time, 2),
                self.laps_completed,
            ])
