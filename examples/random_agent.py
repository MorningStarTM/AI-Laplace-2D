"""Minimal, copy-pasteable example: load the racer2d gym env and drive it
with a random policy, from a plain .py file.

Run it with:
    python examples/random_agent.py
    python examples/random_agent.py --render   # opens a visible window
"""
import argparse

import racer2d  # importing this registers "Racer2D-v0" with gymnasium
import gymnasium as gym


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--map", default="map1_oval", choices=racer2d.available_maps())
    parser.add_argument("--steps", type=int, default=300)
    parser.add_argument("--render", action="store_true", help="open a visible window")
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()

    # render_mode=None (the default) runs fully headless - no display needed.
    env = gym.make(
        "Racer2D-v0",
        map_id=args.map,
        max_steps=args.steps,
        render_mode="human" if args.render else None,
    )

    obs, info = env.reset(seed=args.seed)
    print("observation shape/dtype:", obs.shape, obs.dtype)  # (800, 1280, 3) uint8
    print("action space:", env.action_space)                 # Box(-1, 1, (2,)) -> [steer, throttle]

    total_collisions = 0
    for step in range(args.steps):
        action = env.action_space.sample()  # <-- swap this for your model's output
        obs, reward, terminated, truncated, info = env.step(action)
        total_collisions += int(info["off_track"])
        if terminated or truncated:
            break

    print(f"ran {step + 1} steps, collisions={total_collisions}, laps_completed={info['laps_completed']}")
    env.close()


if __name__ == "__main__":
    main()
