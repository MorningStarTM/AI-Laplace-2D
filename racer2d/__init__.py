"""racer2d: a human-playable 2D top-down racing game, a behavior-cloning
data logger, and a Gymnasium environment wrapping the same simulation.
"""
__version__ = "0.1.0"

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
