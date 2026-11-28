# racer2d

A human-playable 2D top-down racing game, a behavior-cloning data logger, and
a [Gymnasium](https://gymnasium.farama.org/) environment wrapping the same
simulation - so you can drive the same tracks by hand to collect data, or
drive them with a model.

## Requirements

- Python 3.8+
- A display is only needed to actually *see* the game/env (`racer2d-play`, or
  `render_mode="human"`). Training/testing the gym env works fully headless
  (see [Testing headlessly / on a server](#testing-headlessly--on-a-server)).

## Install

**From source (development install):**

```bash
git clone https://github.com/MorningStarTM/AI-Laplace-2D.git
cd AI-Laplace-2D
pip install -e .
```

`-e` (editable) means edits to the `racer2d/` source take effect immediately
without reinstalling - use this if you're working on this repo.

**From a built wheel/sdist** (e.g. once published to PyPI):

```bash
pip install racer2d
```

Both install the `racer2d` package plus three console scripts: `racer2d-play`,
`racer2d-random-agent`, `racer2d-generate-maps`.

### Verify the install

```bash
python -c "import racer2d; print(racer2d.__version__); print(racer2d.available_maps())"
```

Expected output: a version string, then a list of 8 map ids
(`['map1_oval', 'map2_rectangle', ...]`). If this fails, the package either
isn't installed or isn't on `PYTHONPATH` for the Python you're running.

## Play

```bash
racer2d-play
```

Pick a map, drive with WASD, press `R` to start/stop recording a dataset
(screenshots + continuous steer/throttle actions + pose/lap state) to
`./data/`, Esc to quit.

## Gym environment

### Quick test: random-action rollout

No model needed - this is the fastest way to confirm the env actually works
end to end (reset/step/render, map assets loading, collision, gym
registration) right after install:

```bash
racer2d-random-agent --map map1_oval --steps 300
```

Expected output (exact numbers will vary, it's random):
```
episode 0: steps=300 collisions=... laps_completed=0 final_pos=(x, y)
```

Other useful flags:
```bash
racer2d-random-agent --map map7_obstacle_ring --episodes 3 --steps 1000 --seed 0
racer2d-random-agent --render   # opens a visible window instead of running headless
```

### In a plain .py file

Ready-to-run file: [`examples/random_agent.py`](examples/random_agent.py).

```bash
python examples/random_agent.py
python examples/random_agent.py --map map7_obstacle_ring --steps 1000
python examples/random_agent.py --render   # opens a visible window
```

### In a Jupyter notebook

Ready-to-run notebook: [`examples/random_agent_notebook.ipynb`](examples/random_agent_notebook.ipynb)
(`pip install matplotlib` if you don't already have it, then open the file
and run all cells - it loads the env, drives it with random actions, and
displays the first/last observation frame inline with `plt.imshow`). Minimal
version of the same cells:

```python
import racer2d  # importing this registers "Racer2D-v0" with gymnasium
import gymnasium as gym
import matplotlib.pyplot as plt

env = gym.make("Racer2D-v0", map_id="map1_oval", max_steps=300)
obs, info = env.reset(seed=0)
plt.imshow(obs)  # (800, 1280, 3) uint8 RGB frame

for step in range(300):
    action = env.action_space.sample()  # <-- swap for your model's output
    obs, reward, terminated, truncated, info = env.step(action)
    if terminated or truncated:
        break

plt.imshow(obs)
print(info)
env.close()
```

### Using the env in your own code

```python
import gymnasium as gym
import racer2d  # importing this registers "Racer2D-v0" with gymnasium

env = gym.make("Racer2D-v0", map_id="map1_oval")
obs, info = env.reset(seed=0)
print(obs.shape, obs.dtype)        # (800, 1280, 3) uint8 - the camera-following RGB frame
print(env.action_space)            # Box(-1.0, 1.0, (2,), float32) -> [steer, throttle]
print(env.observation_space)

for _ in range(500):
    action = env.action_space.sample()   # replace with your model's output
    obs, reward, terminated, truncated, info = env.step(action)
    if terminated or truncated:
        obs, info = env.reset()
env.close()
```

Or construct it directly without going through `gym.make`:
`from racer2d import RacerEnv; env = RacerEnv(map_id="map1_oval", max_steps=1000)`.

`info` (returned every `reset()`/`step()`) carries: `map_id`, `pos`, `angle`,
`speed`, `checkpoint_idx`, `laps_completed`, `off_track` (whether this tick's
action ended in a wall/obstacle collision). `reward` is a `0.0` stub today -
the primary use case is behavior cloning from logged human play
(`racer2d-play` + `R` to record), not RL - but `info` has everything a real
reward function would need, so one can be layered on later (e.g. a thin
wrapper around `RacerEnv`) without changing the env's observation/action
shape.

### Testing headlessly / on a server

The env (and `racer2d-random-agent` without `--render`) runs with no visible
window by default - fine for CI, a remote training box, or any machine
without a display. If you hit SDL/display errors, force it explicitly before
anything else imports pygame:

```bash
# Linux/macOS
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy racer2d-random-agent --map map1_oval

# Windows (PowerShell)
$env:SDL_VIDEODRIVER="dummy"; $env:SDL_AUDIODRIVER="dummy"; racer2d-random-agent --map map1_oval
```

`render_mode=None` (the default) and `render_mode="rgb_array"` never open a
window regardless; only `render_mode="human"` does.

### Available maps

Pass any of these as `map_id=` (or `--map`):

```python
import racer2d
print(racer2d.available_maps())
```

8 generated maps under `racer2d/maps/` (oval, rectangle, figure-8, serpentine,
L-shape, a large scrolling rally stage, and two with static road obstacles).
Regenerate/tweak them with `racer2d-generate-maps`
(see `racer2d/tools/generate_maps.py`).

## Troubleshooting

- **`ModuleNotFoundError: No module named 'racer2d'`** - the package isn't
  installed for the Python interpreter you're running; re-run `pip install -e .`
  (or `pip install racer2d`) with that same interpreter (`python -m pip install ...`
  if `pip`/`python` resolve to different environments).
- **`No maps found in racer2d/maps/`** - map assets weren't bundled/found;
  run `racer2d-generate-maps` once to (re)generate them.
- **Window/display errors on a server or in CI** - see
  [Testing headlessly / on a server](#testing-headlessly--on-a-server) above.
