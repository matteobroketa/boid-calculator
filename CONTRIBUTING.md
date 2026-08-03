# Contributing

1. Create a focused branch.
2. Install development tools with `python -m pip install -e ".[dev]"`.
3. Run `python scripts/sync_model.py --check`, `ruff check .`, and `pytest`.
4. Run `python scripts/build_standalone.py` after changing website assets.
5. Keep browser and Python trajectory calculations aligned. Any parameter change must begin in `model/model_spec.json` and include parity tests.

Bug reports should include the seed, configuration JSON, world dimensions, browser or Python version, and the smallest reproducible step count.
