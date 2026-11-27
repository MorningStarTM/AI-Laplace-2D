"""Drivable race loop for one map, with per-frame human-play logging."""
import os

import pygame

from .car import Car
from .track import Track
from .logger import EpisodeLogger

WIDTH, HEIGHT = 1280, 800
CAR_IMG = os.path.join(os.path.dirname(__file__), "assets", "car.png")
FPS = 60

THROTTLE_RAMP, THROTTLE_DECAY = 0.12, 0.18
STEER_RAMP, STEER_DECAY = 0.15, 0.22


def _approach(current, target, ramp, decay):
    rate = ramp if target != 0 else decay
    current += (target - current) * rate
    return max(-1.0, min(1.0, current))


def run_race(screen, map_id):
    track = Track(map_id)
    car = Car(CAR_IMG, track.start_pos, track.start_angle)
    logger = EpisodeLogger(map_id, len(track.checkpoints))
    frame_surface = pygame.Surface((track.width, track.height))

    clock = pygame.time.Clock()
    hud_font = pygame.font.SysFont(None, 26)

    throttle, steer = 0.0, 0.0
    next_checkpoint = 0
    laps_completed = 0
    outcome = "quit"
    start_ticks = pygame.time.get_ticks()

    running = True
    while running:
        clock.tick(FPS)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                outcome = "quit"
                running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                outcome = "quit"
                running = False

        if not running:
            break

        keys = pygame.key.get_pressed()
        target_throttle = float(keys[pygame.K_w]) - float(keys[pygame.K_s])
        target_steer = float(keys[pygame.K_d]) - float(keys[pygame.K_a])
        throttle = _approach(throttle, target_throttle, THROTTLE_RAMP, THROTTLE_DECAY)
        steer = _approach(steer, target_steer, STEER_RAMP, STEER_DECAY)

        # Render the clean observation the player is reacting to *before*
        # applying this tick's action, and log that (frame, action) pair.
        off_track = track.is_crashed(car)
        track.draw(frame_surface)
        car.draw(frame_surface)
        logger.log_frame(
            frame_surface, steer, throttle, car.get_position(), car.angle, car.vel,
            next_checkpoint, off_track, laps_completed,
        )

        car.step(throttle, steer)

        # Driving off the road is a soft bounce, not a game over - it still
        # gets logged (off_track=1) so the dataset captures recovery behavior.
        # There's no win condition either: the session is pure free play, so
        # a human can keep generating data for as long as they want. Crossing
        # the finish line after all checkpoints just starts the next lap.
        if track.is_crashed(car):
            car.bounce()
        elif next_checkpoint < len(track.checkpoints) and track.checkpoint_hit(car, next_checkpoint):
            next_checkpoint += 1
        elif next_checkpoint >= len(track.checkpoints) and track.finish_hit(car):
            next_checkpoint = 0
            laps_completed += 1

        screen.blit(frame_surface, (0, 0))
        _draw_hud(screen, hud_font, car, track, next_checkpoint, start_ticks, off_track, laps_completed)
        pygame.display.flip()

    logger.close(outcome)
    return outcome


def _draw_hud(screen, font, car, track, next_checkpoint, start_ticks, off_track, laps_completed):
    elapsed = (pygame.time.get_ticks() - start_ticks) / 1000.0
    progress = f"{next_checkpoint}/{len(track.checkpoints)}"
    lines = [
        f"Map: {track.name}",
        f"Time: {elapsed:5.1f}s",
        f"Speed: {abs(car.vel):4.1f}",
        f"Laps: {laps_completed}",
        f"Checkpoints: {progress}",
        "Esc: quit to menu",
    ]
    for i, line in enumerate(lines):
        surf = font.render(line, True, (255, 255, 255))
        shadow = font.render(line, True, (0, 0, 0))
        screen.blit(shadow, (11, 11 + i * 24))
        screen.blit(surf, (10, 10 + i * 24))

    if off_track:
        warn = font.render("OFF TRACK", True, (255, 80, 80))
        screen.blit(warn, (screen.get_width() - warn.get_width() - 14, 10))
