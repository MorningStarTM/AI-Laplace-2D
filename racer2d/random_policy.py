"""Random-action rollout against RacerEnv - exercises the gym environment
end-to-end without needing a trained model. Useful for smoke-testing the
env right after install, and as a minimal template for wiring in a real
policy (swap the `env.action_space.sample()` call for `model.predict(obs)`).

Usage:
    racer2d-random-agent
    racer2d-random-agent --map map7_obstacle_ring --steps 1000
    racer2d-random-agent --render            # opens a visible window
    python -m racer2d.random_policy --help
"""
import argparse

from .env import RacerEnv, available_maps


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--map", default="map1_oval", choices=available_maps(), help="map id to drive on")
    parser.add_argument("--episodes", type=int, default=1, help="number of episodes to run")
    parser.add_argument("--steps", type=int, default=600, help="max steps per episode")
    parser.add_argument("--render", action="store_true", help="open a visible window instead of running headless")
    parser.add_argument("--seed", type=int, default=None, help="seed for reproducible random actions")
    args = parser.parse_args()

    env = RacerEnv(map_id=args.map, render_mode="human" if args.render else None, max_steps=args.steps)
    env.action_space.seed(args.seed)

    for episode in range(args.episodes):
        obs, info = env.reset(seed=args.seed)
        collisions = 0
        step_idx = 0
        for step_idx in range(args.steps):
            action = env.action_space.sample()
            obs, reward, terminated, truncated, info = env.step(action)
            collisions += int(info["off_track"])
            if terminated or truncated:
                break
        print(
            f"episode {episode}: steps={step_idx + 1} collisions={collisions} "
            f"laps_completed={info['laps_completed']} final_pos={info['pos']}"
        )

    env.close()


if __name__ == "__main__":
    main()
