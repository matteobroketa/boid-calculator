#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tag")
    args = parser.parse_args()
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    init = (ROOT / "src" / "boid_calculator" / "__init__.py").read_text(encoding="utf-8")
    spec = json.loads((ROOT / "model" / "model_spec.json").read_text(encoding="utf-8"))
    project_version = re.search(r'^version = "([^"]+)"', pyproject, re.MULTILINE).group(1)
    package_version = re.search(r'^__version__ = "([^"]+)"', init, re.MULTILINE).group(1)
    versions = {project_version, package_version, spec["engine_version"]}
    if len(versions) != 1:
        raise SystemExit(f"Version mismatch: {sorted(versions)}")
    if args.tag and args.tag.removeprefix("v") != project_version:
        raise SystemExit(f"Tag {args.tag} does not match package version {project_version}")
    print(project_version)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
