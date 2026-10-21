import json
import pytest

from boid_calculator import SimulationConfig, load_model_spec, presets


def test_defaults_match_authoritative_spec():
    spec = load_model_spec()
    config = SimulationConfig.defaults().to_dict()
    assert config == {name: item["default"] for name, item in spec["parameters"].items()}


def test_all_presets_validate():
    assert set(presets()) == {"murmuration", "bait_ball", "migration", "crystal_swarm", "nocturne"}
    for name in presets():
        SimulationConfig.preset(name)


def test_invalid_radius_is_rejected():
    with pytest.raises(ValueError, match="separation_radius"):
        SimulationConfig(perception=25, separation_radius=30)


def test_browser_wrapper_json_is_accepted():
    config = SimulationConfig.from_json(json.dumps({"config": {"seed": 17, "boundary": "contain"}}))
    assert config.seed == 17
    assert config.boundary == "contain"


@pytest.mark.parametrize("value", [float("nan"), float("inf"), -float("inf")])
@pytest.mark.parametrize("name", ["max_speed", "max_force", "perception", "time_scale"])
def test_nonfinite_configuration_is_rejected(name, value):
    with pytest.raises(ValueError, match="finite"):
        SimulationConfig.from_dict({name: value})


@pytest.mark.parametrize("value", [None, [], "invalid", 1])
def test_configuration_settings_must_be_an_object(value):
    with pytest.raises(ValueError, match="object"):
        SimulationConfig.from_dict(value)
