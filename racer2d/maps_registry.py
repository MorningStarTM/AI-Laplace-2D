"""Lists the generated maps for the menu screen."""
import json
import os

MAPS_DIR = os.path.join(os.path.dirname(__file__), "maps")


def list_maps():
    maps = []
    if not os.path.isdir(MAPS_DIR):
        return maps
    for map_id in sorted(os.listdir(MAPS_DIR)):
        map_dir = os.path.join(MAPS_DIR, map_id)
        config_path = os.path.join(map_dir, "config.json")
        if not os.path.isfile(config_path):
            continue
        with open(config_path) as f:
            config = json.load(f)
        maps.append({
            "id": map_id,
            "name": config.get("name", map_id),
            "thumbnail": os.path.join(map_dir, "thumbnail.png"),
        })
    return maps
