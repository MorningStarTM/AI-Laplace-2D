"""One-off generator for the game's track assets.

Produces, for each map id: background.png (visual track), border_mask.png
(RGBA collision mask - opaque = wall, transparent = drivable), thumbnail.png
(menu preview) and config.json (start pose, ordered checkpoints, finish line).

Run with: python game/tools/generate_maps.py
"""
import json
import math
import os

from PIL import Image, ImageDraw

OUT_DIR = os.path.join(os.path.dirname(__file__), "..", "maps")
WIDTH, HEIGHT = 1280, 800
TRACK_WIDTH = 200
CHECKPOINT_RADIUS = 90
NUM_GATES = 6

GRASS = (34, 120, 56)
ROAD = (70, 70, 78)
CURB_DARK = (190, 40, 40)
CENTERLINE = (235, 235, 235)
START_MARK = (250, 210, 30)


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
    n_per_side = 6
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


MAPS = [
    ("map1_oval", "Oval Circuit", oval_waypoints),
    ("map2_rectangle", "Rectangle Ring", rectangle_waypoints),
    ("map3_figure8", "Figure-Eight", figure_eight_waypoints),
    ("map4_wavy", "Serpentine Loop", wavy_loop_waypoints),
    ("map5_lshape", "L-Shape Circuit", l_shape_waypoints),
]


def _gates_from_path(points, count=NUM_GATES):
    n = len(points)
    step = max(n // count, 1)
    idxs = [(i * step) % n for i in range(count)]
    return [points[i] for i in idxs]


def generate_map(map_id, name, waypoint_fn):
    points = waypoint_fn()

    # Drivable mask: white road on black background.
    mask_img = Image.new("L", (WIDTH, HEIGHT), 0)
    _draw_thick_path(ImageDraw.Draw(mask_img), points, TRACK_WIDTH, 255)

    # Visual background: grass + curb outline + road + dashed centerline.
    bg = Image.new("RGB", (WIDTH, HEIGHT), GRASS)
    bg_draw = ImageDraw.Draw(bg)
    _draw_thick_path(bg_draw, points, TRACK_WIDTH + 14, CURB_DARK)
    _draw_thick_path(bg_draw, points, TRACK_WIDTH, ROAD)
    for i in range(0, len(points), 2):
        x, y = points[i]
        bg_draw.ellipse((x - 3, y - 3, x + 3, y + 3), fill=CENTERLINE)

    # Collision mask: fully opaque (wall) everywhere except the drivable road.
    border = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 255))
    border.paste((0, 0, 0, 0), (0, 0), mask_img)

    gates = _gates_from_path(points, NUM_GATES)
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
        "width": WIDTH,
        "height": HEIGHT,
        "start_pos": [start_pos[0], start_pos[1]],
        "start_angle": start_angle,
        "checkpoints": [list(c) for c in checkpoints],
        "finish_line": list(finish_line),
    }
    with open(os.path.join(map_dir, "config.json"), "w", newline="\n") as f:
        json.dump(config, f, indent=2)

    print(f"generated {map_id}: {name} ({len(checkpoints)} checkpoints)")


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    for map_id, name, fn in MAPS:
        generate_map(map_id, name, fn)


if __name__ == "__main__":
    main()
