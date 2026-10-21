import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def test_generated_model_assets_are_current():
    subprocess.run([sys.executable, "scripts/sync_model.py", "--check"], cwd=ROOT, check=True)


def test_site_assets_exist_and_index_references_them():
    index = (ROOT / "site" / "index.html").read_text(encoding="utf-8")
    for asset in ("assets/styles.css", "assets/model.js", "assets/config.js", "assets/app.js"):
        assert asset in index
        assert (ROOT / "site" / asset).exists()


def test_package_and_source_specs_are_identical():
    source = json.loads((ROOT / "model" / "model_spec.json").read_text())
    package = json.loads((ROOT / "src" / "boid_calculator" / "model_spec.json").read_text())
    assert source == package
