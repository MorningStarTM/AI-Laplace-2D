"""Shared simulation helpers used by both the human-playable game loop
(play.py) and the gym environment (env.py), so the physics/collision/
progress logic can't silently drift out of sync between the two front-ends.
"""


def camera_offset(car_x, car_y, world_w, world_h, view_w, view_h):
    """Top-left of the viewport in world space, centered on the car and
    clamped so we never scroll past the track edges. When the track is
    smaller than the viewport on an axis, center it instead of clamping."""
    if world_w <= view_w:
        cam_x = (world_w - view_w) / 2
    else:
        cam_x = max(0, min(car_x - view_w / 2, world_w - view_w))
    if world_h <= view_h:
        cam_y = (world_h - view_h) / 2
    else:
        cam_y = max(0, min(car_y - view_h / 2, world_h - view_h))
    return cam_x, cam_y


def step_and_resolve(car, track, steer, throttle):
    """Advance physics by one tick and resolve any wall/obstacle collision.

    A collision snaps position back to the last non-colliding spot (not just
    damping velocity in place) - otherwise a slow graze leaves the car's
    sprite embedded in the wall mask forever. Angle is reverted only if THAT
    alone is still causing the overlap (rotating in place can push the
    rotated sprite into a wall even with x/y unchanged) - keeping the new
    angle whenever a position-only revert already clears the collision is
    what lets a driver steer the car away from a wall it's pinned against,
    instead of being frozen facing it until a dead-straight reverse.

    Returns True if this tick's action ended in a collision.
    """
    prev_x, prev_y, prev_angle = car.x, car.y, car.angle
    car.step(throttle, steer)
    crashed = track.is_crashed(car)
    if crashed:
        car.x, car.y = prev_x, prev_y
        if track.is_crashed(car):
            car.angle = prev_angle
        car.bounce()
    return crashed


def advance_progress(track, car, next_checkpoint, laps_completed):
    """Checkpoint/finish-line progress for one tick. Only meaningful to call
    when the tick did NOT end in a collision (driving through a wall doesn't
    count as reaching a gate). Crossing the finish line after every
    checkpoint just starts the next lap - there's no win condition, so a
    session can keep generating data/running for as long as wanted."""
    if next_checkpoint < len(track.checkpoints) and track.checkpoint_hit(car, next_checkpoint):
        next_checkpoint += 1
    elif next_checkpoint >= len(track.checkpoints) and track.finish_hit(car):
        next_checkpoint = 0
        laps_completed += 1
    return next_checkpoint, laps_completed
