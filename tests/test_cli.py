from pathlib import Path

from boid_calculator.cli import main


def test_cli_simulate_csv(tmp_path: Path):
    output = tmp_path / "trajectory.csv"
    result = main([
        "simulate",
        "--count", "20",
        "--steps", "3",
        "--sample-every", "1",
        "--output", str(output),
    ])
    assert result == 0
    assert output.exists()
    assert len(output.read_text().splitlines()) == 1 + 4 * 20


def test_cli_schema(tmp_path: Path):
    output = tmp_path / "schema.json"
    assert main(["schema", "--output", str(output)]) == 0
    assert '"parameters"' in output.read_text()
