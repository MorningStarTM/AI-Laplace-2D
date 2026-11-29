"""racer2d: a human-playable 2D top-down racing game, a behavior-cloning
data logger, and a Gymnasium environment wrapping the same simulation.
"""
try:
    # Single source of truth is pyproject.toml's [project].version - reading
    # it from installed package metadata means __version__ can't silently
    # drift out of sync with it the way a second hardcoded string would.
    from importlib.metadata import version as _version

    __version__ = _version("racer2d")
except Exception:
    __version__ = "0.0.0+unknown"

from .env import RacerEnv, available_maps

try:
    import gymnasium

    gymnasium.register(
        id="Racer2D-v0",
        entry_point="racer2d.env:RacerEnv",
    )
except Exception:
    # Registration is a convenience (lets gymnasium.make("Racer2D-v0", ...)
    # work); importing racer2d directly to use RacerEnv() still works fine
    # without it, so a registration hiccup shouldn't break the import.
    pass

__all__ = ["RacerEnv", "available_maps", "__version__"]
