# Python API

## Core objects

- `SimulationConfig`: every browser parameter, validation, presets, JSON conversion.
- `BoidSimulation`: deterministic initialization, fixed-step advancement, resize behavior, interactions, and metrics.
- `BoidState`: complete positions, velocities, phases, scales, neighbor counts, time, and predator state.
- `Obstacle`, `PointerField`, `PredatorState`: environmental actors.
- `Trajectory`, `TrajectoryFrame`: collected trajectory records.

## Step control

`simulation.step()` advances one exact physics update of `1 / physics_hz` seconds. `simulation.step(120)` advances 120 updates. `advance_real_time(seconds)` applies `time_scale` before converting elapsed time to a whole number of fixed steps.

`iter_trajectory()` yields state copies without forcing the full trajectory into memory. Use it for long simulations and stream directly into `write_csv()` or `write_jsonl()`.

## Browser configuration compatibility

The browser's exported JSON can be passed directly to `load_configuration()`. Obstacles accept either the browser key `r` or the package key `radius`.

## Numerical parity

The browser and Python engines share the same model definition, Mulberry32 initialization, force equations, boundary logic, and metrics. Browser state uses typed floating-point arrays while Python uses native double-precision floats, so trajectories are model-equivalent and deterministic within each runtime but are not asserted to remain bit-identical indefinitely across runtimes.
