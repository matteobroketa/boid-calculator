.PHONY: install sync check test lint build standalone clean

install:
	python -m pip install -e ".[dev]"

sync:
	python scripts/sync_model.py

check:
	python scripts/sync_model.py --check
	python scripts/check_version.py
	python -m pytest
	ruff check .
	node --check site/assets/model.js
	node --check site/assets/app.js

test:
	python -m pytest

lint:
	ruff check .

build:
	python -m build
	python -m twine check dist/*.whl dist/*.tar.gz

standalone:
	python scripts/build_standalone.py

clean:
	rm -rf build dist .pytest_cache .ruff_cache .coverage htmlcov
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
	find . -type d -name '*.egg-info' -prune -exec rm -rf {} +
