"""One-off generator for the game's track assets.

Produces, for each map id: background.png (visual track), border_mask.png
(RGBA collision mask - opaque = wall, transparent = drivable), thumbnail.png
(menu preview) and config.json (start pose, ordered checkpoints, finish line).

Run with: racer2d-generate-maps (or `python -m racer2d.tools.generate_maps`)
"""
import json
import math
import os
import random
import zlib

from PIL import Image, ImageDraw

OUT_DIR = os.path.join(os.path.dirname(__file__), "..", "maps")
WIDTH, HEIGHT = 1280, 800
TRACK_WIDTH = 200
CHECKPOINT_RADIUS = 90
NUM_GATES = 6

# The rally map is a world much bigger than the 1280x800 viewport, so the
# in-game camera has to scroll/follow the car instead of showing it all at
# once. The canvas is generously larger than the track shape itself (comments
# in rally_waypoints() explain the margin) so the camera can keep the car
# dead-center for the whole lap without ever hitting the world-edge clamp.
RALLY_WIDTH, RALLY_HEIGHT = 4200, 2800

GRASS = (34, 120, 56)
ROAD = (70, 70, 78)
CURB_DARK = (190, 40, 40)
CENTERLINE = (235, 235, 235)
START_MARK = (250, 210, 30)
OBSTACLE_FILL = (120, 75, 35)
OBSTACLE_RIM = (235, 150, 40)
OBSTACLE_RADIUS = 30
OBSTACLE_WALL_MARGIN = 16  # drivable gap always left between an obstacle and the road edge


def _closed(points):
    return points + [points[0]]


def _draw_thick_path(draw, points, width, fill):
    pts = _closed(points)
    for a, b in zip(pts[:-1], pts[1:]):
        draw.line([a, b], fill=fill, width=width)
    r = width / 2
    for (x, y) in pts[:-1]:
        draw.ellipse((x - r, y - r, x + r, y + r), fill=fill)


def oval_waypoints():
    cx, cy = WIDTH / 2, HEIGHT / 2
    rx, ry = 480, 280
    n = 32
    return [
        (cx + rx * math.cos(2 * math.pi * i / n), cy + ry * math.sin(2 * math.pi * i / n))
        for i in range(n)
    ]


def rectangle_waypoints():
    margin_x, margin_y = 160, 140
    x0, y0 = margin_x, margin_y
    x1, y1 = WIDTH - margin_x, HEIGHT - margin_y
    corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    n_per_side = 14
    pts = []
    for i in range(4):
        ax, ay = corners[i]
        bx, by = corners[(i + 1) % 4]
        for s in range(n_per_side):
            t = s / n_per_side
            pts.append((ax + (bx - ax) * t, ay + (by - ay) * t))
    return pts


def figure_eight_waypoints():
    cx, cy = WIDTH / 2, HEIGHT / 2
    a, b = 460, 250
    n = 48
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        x = cx + a * math.sin(t)
        y = cy + b * math.sin(t) * math.cos(t)
        pts.append((x, y))
    return pts


def wavy_loop_waypoints():
    cx, cy = WIDTH / 2, HEIGHT / 2
    r0, amp, lobes, n = 330, 80, 5, 60
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        r = r0 + amp * math.sin(lobes * t)
        pts.append((cx + r * math.cos(t), cy + r * math.sin(t)))
    return pts


def l_shape_waypoints():
    return [
        (150, 150), (900, 150), (900, 420), (1130, 420), (1130, 680),
        (430, 680), (430, 480), (150, 480),
    ]


def rally_waypoints():
    """A long, sprawling loop that doesn't fit on one screen - a wavy ring
    stretched across the full RALLY_WIDTH x RALLY_HEIGHT world, so driving
    it requires the camera to scroll/follow the car. The track shape's own
    extent (rx/ry + amp, centered on the canvas) is kept well inside the
    canvas edges - at least one viewport's-worth of margin (640/400 px) on
    every side - so the camera never needs to clamp against the world edge."""
    cx, cy = RALLY_WIDTH / 2, RALLY_HEIGHT / 2
    rx, ry = 1150, 700
    lobes, amp, n = 7, 160, 120
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        r_mod = 1 + (amp / rx) * math.sin(lobes * t)
        pts.append((cx + rx * r_mod * math.cos(t), cy + ry * r_mod * math.sin(t)))
    return pts


MAPS = [
    ("map1_oval", "Oval Circuit", oval_waypoints, {}),
    ("map2_rectangle", "Rectangle Ring", rectangle_waypoints, {}),
    ("map3_figure8", "Figure-Eight", figure_eight_waypoints, {}),
    ("map4_wavy", "Serpentine Loop", wavy_loop_waypoints, {}),
    ("map5_lshape", "L-Shape Circuit", l_shape_waypoints, {}),
    (
        "map6_rally", "Rally Stage", rally_waypoints,
        {"width": RALLY_WIDTH, "height": RALLY_HEIGHT, "num_gates": 10},
    ),
    (
        "map7_obstacle_ring", "Obstacle Ring", rectangle_waypoints,
        {
            # Hand-placed to match a reference layout: one small dot on the
            # top straight, a circle tucked at the island's top-right corner,
            # a tall oval centered in the right straight, plain circles on
            # the left/bottom straights, and one at the bottom-left corner.
            # Each entry is (path_idx, sideways_offset, rx, ry); rectangle_
            # waypoints() lays out 56 points as 4 sides of 14 (top 0-13,
            # right 14-27, bottom 28-41, left 42-55), offset 0 = dead-center
            # of the road (always safe, even through a rounded corner).
            "obstacle_specs": [
                (6, -70, 14, 14),     # top straight, small, hugging the outer wall
                (12, 70, 26, 26),     # top straight, right end, hugging the island corner
                (20, 0, 22, 55),      # right straight, tall oval, centered
                (48, 0, 26, 26),      # left straight, centered
                (34, 0, 26, 26),      # bottom straight, centered
                (41, 0, 26, 26),      # bottom-left corner, centered
            ],
        },
    ),
    (
        "map8_obstacle_rally", "Obstacle Rally", rally_waypoints,
        {"width": RALLY_WIDTH, "height": RALLY_HEIGHT, "num_gates": 10, "num_obstacles": 16},
    ),
]


def _gate_indices(points, count):
    n = len(points)
    step = max(n // count, 1)
    return [(i * step) % n for i in range(count)]


def _perp_at(points, idx):
    """Unit sideways direction at a path index, same convention used to
    offset gates/obstacles off the centerline (rotate the local travel
    direction 90 degrees)."""
    n = len(points)
    p = points[idx]
    nxt = points[(idx + 1) % n]
    dx, dy = nxt[0] - p[0], nxt[1] - p[1]
    length = math.hypot(dx, dy) or 1.0
    return (-dy / length, dx / length)


def _offset_point(points, idx, offset):
    p = points[idx]
    perp = _perp_at(points, idx)
    return (p[0] + perp[0] * offset, p[1] + perp[1] * offset)


def _scatter_obstacles(points, gate_idxs, count, radius, seed):
    """Pick `count` spots along the path, offset sideways off the centerline,
    for static in-road obstacles. Spots near a checkpoint/finish gate are
    skipped (so a gate is never blocked), spots are kept spread out along the
    loop, and the sideways offset is capped so a passable gap always remains
    on the other side of the road."""
    n = len(points)
    rng = random.Random(seed)

    # Exclusion window scales with path resolution so a short, coarse path
    # (e.g. the rectangle's ~24 points) doesn't get entirely swallowed by a
    # handful of gates each excluding a fixed number of points.
    half_window = max(1, n // (max(len(gate_idxs), 1) * 6))
    near_gate = set()
    for gi in gate_idxs:
        for d in range(-half_window, half_window + 1):
            near_gate.add((gi + d) % n)

    candidates = [i for i in range(n) if i not in near_gate]
    rng.shuffle(candidates)

    min_sep = max(3, n // max(count * 2, 1))
    chosen_idxs = []
    obstacles = []
    for idx in candidates:
        if len(obstacles) >= count:
            break
        if any(min(abs(idx - c), n - abs(idx - c)) < min_sep for c in chosen_idxs):
            continue
        max_offset = TRACK_WIDTH / 2 - radius - OBSTACLE_WALL_MARGIN
        offset = rng.uniform(-max_offset, max_offset)
        ox, oy = _offset_point(points, idx, offset)
        obstacles.append((ox, oy, radius, radius))
        chosen_idxs.append(idx)
    return obstacles


def generate_map(map_id, name, waypoint_fn, width=WIDTH, height=HEIGHT, num_gates=NUM_GATES,
                  num_obstacles=0, obstacle_specs=None):
    points = waypoint_fn()

    # Drivable mask: white road on black background.
    mask_img = Image.new("L", (width, height), 0)
    _draw_thick_path(ImageDraw.Draw(mask_img), points, TRACK_WIDTH, 255)

    gate_idxs = _gate_indices(points, num_gates)

    if obstacle_specs is not None:
        # Hand-placed: each spec is (path_idx, sideways_offset, rx, ry),
        # resolved against this map's own waypoints - precise control over
        # where/how big each obstacle is, instead of the random scatter.
        obstacles = [
            (*_offset_point(points, idx, offset), rx, ry)
            for idx, offset, rx, ry in obstacle_specs
        ]
    elif num_obstacles:
        # zlib.crc32, not the builtin hash(): str hashing is randomized per
        # process (PYTHONHASHSEED), which would silently reshuffle obstacle
        # placement - including mismatching the actual baked PNG - on every
        # run of this script.
        seed = zlib.crc32(map_id.encode())
        obstacles = _scatter_obstacles(points, gate_idxs, num_obstacles, OBSTACLE_RADIUS, seed=seed)
    else:
        obstacles = []

    if obstacles:
        mask_draw = ImageDraw.Draw(mask_img)
        for ox, oy, rx, ry in obstacles:
            mask_draw.ellipse((ox - rx, oy - ry, ox + rx, oy + ry), fill=0)

    # Visual background: grass + curb outline + road + dashed centerline.
    bg = Image.new("RGB", (width, height), GRASS)
    bg_draw = ImageDraw.Draw(bg)
    _draw_thick_path(bg_draw, points, TRACK_WIDTH + 14, CURB_DARK)
    _draw_thick_path(bg_draw, points, TRACK_WIDTH, ROAD)
    for i in range(0, len(points), 2):
        x, y = points[i]
        bg_draw.ellipse((x - 3, y - 3, x + 3, y + 3), fill=CENTERLINE)
    for ox, oy, rx, ry in obstacles:
        bg_draw.ellipse((ox - rx, oy - ry, ox + rx, oy + ry), fill=OBSTACLE_FILL, outline=OBSTACLE_RIM, width=4)
        bg_draw.ellipse((ox - rx * 0.4, oy - ry * 0.4, ox + rx * 0.4, oy + ry * 0.4), fill=OBSTACLE_RIM)

    # Collision mask: fully opaque (wall) everywhere except the drivable road.
    border = Image.new("RGBA", (width, height), (0, 0, 0, 255))
    border.paste((0, 0, 0, 0), (0, 0), mask_img)

    gates = [points[i] for i in gate_idxs]
    start_pos = gates[0]
    next_pt = points[1] if len(points) > 1 else points[0]
    dx, dy = next_pt[0] - start_pos[0], next_pt[1] - start_pos[1]
    start_angle = math.degrees(math.atan2(-dx, -dy))

    finish_line = (start_pos[0], start_pos[1], CHECKPOINT_RADIUS)
    checkpoints = [(p[0], p[1], CHECKPOINT_RADIUS) for p in gates[1:]]

    fx, fy = start_pos
    bg_draw.ellipse((fx - 10, fy - 10, fx + 10, fy + 10), fill=START_MARK)

    map_dir = os.path.join(OUT_DIR, map_id)
    os.makedirs(map_dir, exist_ok=True)
    bg.save(os.path.join(map_dir, "background.png"))
    border.save(os.path.join(map_dir, "border_mask.png"))
    bg.resize((300, 188)).save(os.path.join(map_dir, "thumbnail.png"))

    config = {
        "name": name,
        "width": width,
        "height": height,
        "start_pos": [start_pos[0], start_pos[1]],
        "start_angle": start_angle,
        "checkpoints": [list(c) for c in checkpoints],
        "finish_line": list(finish_line),
    }
    with open(os.path.join(map_dir, "config.json"), "w", newline="\n") as f:
        json.dump(config, f, indent=2)

    print(f"generated {map_id}: {name} ({len(checkpoints)} checkpoints, {width}x{height})")


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    for map_id, name, fn, overrides in MAPS:
        generate_map(
            map_id, name, fn,
            width=overrides.get("width", WIDTH),
            height=overrides.get("height", HEIGHT),
            num_gates=overrides.get("num_gates", NUM_GATES),
            num_obstacles=overrides.get("num_obstacles", 0),
            obstacle_specs=overrides.get("obstacle_specs"),
        )


if __name__ == "__main__":
    main()
