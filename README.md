# Boid Calculator

This browser and Python package share the same parameter specification, presets, force equations, boundary models, obstacle logic, predator behavior, seeded initialization, and collective metrics.

## Repository layout

```text
boid-calculator/
├── site/                         GitHub Pages application
│   ├── index.html
│   └── assets/
├── src/boid_calculator/          Installable Python package
├── model/model_spec.json         Authoritative shared parameters and presets
├── examples/                     Python examples
├── tests/                        Model, determinism, boundary, and export tests
├── docs/                         Equations, API, release, and settings guidance
├── scripts/
│   ├── sync_model.py             Synchronize shared model assets
│   └── build_standalone.py       Produce a single-file offline HTML build
└── .github/                      CI, Pages, releases, Dependabot, and templates
```

## Features

- Fixed-step movement calculation with interpolated rendering.
- Separation, alignment, cohesion, organic drift, and deterministic flow fields.
- Metric-radius or nearest-neighbor topological interaction.
- Configurable perception radius, field of view, blind-spot separation, speed, and steering limits.
- Toroidal wrapping, smooth hard containment, soft containment, and elastic reflection.
- Pointer attraction and repulsion, draggable obstacles, and an autonomous predator.
- Five coordinated presets.
- Live polarization, mean speed, accepted-neighbor, spacing, frame-rate, and physics-load measurements.
- Adaptive rendering, persistent trails, multiple color mappings, perception halos, velocity vectors, and spatial-grid overlays.
- PNG snapshots, JSON configuration exchange, CSV metric export, and shareable state links.

## Python installation

From a release wheel:

```bash
python -m pip install boid_calculator-1.0.0-py3-none-any.whl
```

From PyPI after trusted publishing is enabled:

```bash
python -m pip install boid-calculator
```

For local development:

```bash
git clone https://github.com/matteobroketa/boid-calculator.git
cd boid-calculator
python -m pip install -e ".[dev]"
```

## Python quick start

```python
from boid_calculator import (
    BoidSimulation,
    Obstacle,
    SimulationConfig,
    collect_trajectory,
    write_csv,
)

config = SimulationConfig.preset(
    "murmuration",
    count=200,
    seed=2026,
    boundary="contain",
    alignment=1.3,
)

simulation = BoidSimulation(
    config,
    width=1280,
    height=720,
    obstacles=[Obstacle(x=640, y=360, radius=55)],
)

trajectory = collect_trajectory(
    simulation,
    steps=1200,
    sample_every=10,
    include_metrics=True,
)

write_csv(trajectory, "trajectory.csv")
print(simulation.metrics())
```

## Exact step trajectories

`BoidSimulation.step()` advances exact physics steps:

```python
simulation.step()       # one update of 1 / physics_hz seconds
simulation.step(120)    # 120 exact updates
```

For long runs, stream state copies rather than retaining every frame:

```python
from boid_calculator import write_jsonl

frames = simulation.iter_trajectory(
    steps=100_000,
    sample_every=100,
    include_initial=True,
)
write_jsonl(frames, "long-run.jsonl")
```

`advance_real_time(seconds)` converts elapsed wall-clock time through `time_scale` and `physics_hz` into fixed steps.

## CLI

Generate a trajectory:

```bash
boid-calculator simulate \
  --preset migration \
  --count 250 \
  --seed 42 \
  --boundary contain \
  --steps 2400 \
  --sample-every 10 \
  --output migration.csv
```

Use a configuration exported by the browser:

```bash
boid-calculator simulate \
  --config boid-config-8417.json \
  --steps 1200 \
  --format jsonl \
  --metrics \
  --output run.jsonl
```

Inspect the shared model:

```bash
boid-calculator parameters
boid-calculator parameters --json
boid-calculator presets
boid-calculator schema --output model-spec.json
```

Configuration imports validate every setting and obstacle before changing the browser simulation. Invalid files leave the active configuration and obstacles intact. Numeric values must be finite, obstacle radii must be positive, and separation radius must not exceed perception. The browser keeps those two sliders consistent so exported files also load in Python. Corrupt saved browser preferences fall back to defaults.

## Shared parameter model

`model/model_spec.json` is authoritative. It records every parameter's type, default, range, step size, category, description, and whether it affects trajectories.

After editing the model specification, regenerate both consumers:

```bash
python scripts/sync_model.py
```

CI runs `python scripts/sync_model.py --check` and fails when browser and package copies are stale.

Visual parameters are available through `SimulationConfig` for complete browser configuration compatibility. They do not alter Python trajectories except `boid_size`, which contributes to the visible inset used by the hard containment boundary.

For the complete calculation definitions, see [docs/model-equations.md](docs/model-equations.md).

## Boundary models

- `wrap`: positions crossing one edge re-enter from the opposite edge; neighbor displacements are toroidal.
- `contain`: agents anticipate the edge, reserve steering authority for inward turning, and use a final inset constraint as a safety guarantee.
- `soft`: agents receive an increasing inward force near the edge but may briefly move outside the visible region.
- `bounce`: agents are clamped to the edge and their outward velocity component is reflected.

## Metrics

Resetting the browser simulation (including a new seed, preset, or imported configuration) starts a fresh metrics history, so CSV exports do not mix separate runs. Pause and single-step controls display the latest completed physics state.

The browser and Python package expose:

- Polarization: magnitude of the mean unit heading, from zero to one.
- Mean speed: mean scalar agent speed.
- Mean neighbors: mean accepted neighbor count after distance, field-of-view, and topology filtering.
- Mean nearest spacing: sampled nearest-neighbor distance.

## Determinism and cross-runtime parity

The implementations use the same Mulberry32 seed generator and the same model equations. Re-running the same configuration in the same runtime reproduces the same trajectory.

The browser stores state in typed floating-point arrays while Python uses native double-precision floats. The two implementations are therefore intended to be model-equivalent rather than indefinitely bit-identical across runtimes. Exported parameters, initial seed semantics, behaviors, and metrics remain aligned.

## Build the standalone HTML

```bash
python scripts/build_standalone.py
```

This creates `dist/boid-calculator.html`, which can be opened locally without a web server and is attached to tagged GitHub releases.

## Test and package

```bash
python scripts/sync_model.py --check
python -m pytest
node --test tests/*.test.cjs
npm ci
npx playwright install chromium
npm run test:browser
ruff check .
python -m build
python -m twine check dist/*.whl dist/*.tar.gz
```

Browser checks run against the Pages source by default. After building, run `npm run test:browser -- dist/boid-calculator.html` to check the standalone artifact too. On Linux, use `npx playwright install --with-deps chromium` if browser system libraries are missing.

## Scientific scope

This is a configurable agent-based movement model, not a claim of universal biological accuracy. Parameter values should be calibrated against the species, scale, and experimental system being studied.

## Contributing and support

See [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md), and the issue templates before submitting changes. Trajectory-affecting changes must preserve browser/Python parity and update the shared specification.

## License

MIT. See [LICENSE](LICENSE).
