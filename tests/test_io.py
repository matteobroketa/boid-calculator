import json

import pytest

from boid_calculator import Obstacle, SimulationConfig
from boid_calculator.io import load_configuration, save_configuration


def test_configuration_round_trip_with_obstacles(tmp_path):
    path = tmp_path / "config.json"
    config = SimulationConfig.preset("migration", seed=42)
    obstacles = [Obstacle(-10, 20, 3)]
    save_configuration(path, config, obstacles)
    restored, restored_obstacles = load_configuration(path)
    assert restored == config
    assert restored_obstacles == obstacles


def test_legacy_browser_radius_key_is_accepted(tmp_path):
    path = tmp_path / "config.json"
    path.write_text(json.dumps({"config": {"seed": 42}, "obstacles": [{"x": 10, "y": 20, "r": 3}]}))
    config, obstacles = load_configuration(path)
    assert config.seed == 42
    assert obstacles == [Obstacle(10, 20, 3)]


@pytest.mark.parametrize("obstacles", [None, {}, [None], [{"x": 10}], [{"x": 10, "y": 20, "radius": -1}], [{"x": "10", "y": 20, "radius": 3}]])
def test_malformed_obstacles_are_rejected(tmp_path, obstacles):
    path = tmp_path / "config.json"
    path.write_text(json.dumps({"config": {}, "obstacles": obstacles}))
    with pytest.raises((ValueError, TypeError), match="Obstacle"):
        load_configuration(path)


@pytest.mark.parametrize("field", ["x", "y", "radius"])
@pytest.mark.parametrize("value", [float("nan"), float("inf"), -float("inf")])
def test_nonfinite_obstacles_are_rejected(field, value):
    values = {"x": 10, "y": 20, "radius": 3, field: value}
    with pytest.raises(ValueError, match="finite"):
        Obstacle(**values)
