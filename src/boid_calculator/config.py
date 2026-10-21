"""Configuration and preset handling for the boid model."""
from __future__ import annotations

from dataclasses import asdict, dataclass, fields
import json
import math
from importlib.resources import files
from typing import Any, ClassVar, Literal

Boundary = Literal["wrap", "contain", "soft", "bounce"]
ColorMode = Literal["heading", "speed", "neighbors", "mono"]


def load_model_spec() -> dict[str, Any]:
    """Return the authoritative model specification bundled with the package."""
    resource = files("boid_calculator").joinpath("model_spec.json")
    return json.loads(resource.read_text(encoding="utf-8"))


_SPEC = load_model_spec()


@dataclass(slots=True)
class SimulationConfig:
    """All parameters exposed by the browser visualizer.

    Parameters marked as visual-only do not alter trajectories except ``boid_size``,
    which contributes to the visible inset used by the ``contain`` boundary.
    """

    count: int = 420
    time_scale: float = 1.0
    physics_hz: int = 120
    seed: int = 8417
    separation: float = 2.15
    alignment: float = 1.05
    cohesion: float = 0.78
    wander: float = 0.14
    max_speed: float = 128.0
    max_force: float = 112.0
    perception: float = 76.0
    separation_radius: float = 27.0
    fov: float = 285.0
    neighbor_count: int = 7
    topological: bool = True
    blind_separation: bool = True
    boundary: Boundary = "wrap"
    flow: float = 0.12
    obstacle_force: float = 2.4
    predator_force: float = 3.2
    predator: bool = False
    color_mode: ColorMode = "heading"
    trail: float = 0.82
    boid_size: float = 1.0
    glow: float = 1.1
    vectors: bool = False
    halos: bool = False
    show_grid: bool = False
    adaptive: bool = True

    PARAMETER_NAMES: ClassVar[frozenset[str]] = frozenset(_SPEC["parameters"])

    def __post_init__(self) -> None:
        self.validate()

    @classmethod
    def defaults(cls) -> "SimulationConfig":
        return cls.from_dict({name: item["default"] for name, item in _SPEC["parameters"].items()})

    @classmethod
    def preset(cls, name: str, **overrides: Any) -> "SimulationConfig":
        """Create a configuration from a browser preset."""
        presets = _SPEC["presets"]
        if name not in presets:
            choices = ", ".join(sorted(presets))
            raise ValueError(f"Unknown preset {name!r}; choose from {choices}")
        values = {key: item["default"] for key, item in _SPEC["parameters"].items()}
        values.update(presets[name])
        values.update(overrides)
        return cls.from_dict(values)

    @classmethod
    def from_dict(cls, values: dict[str, Any], *, strict: bool = True) -> "SimulationConfig":
        if not isinstance(values, dict):
            raise ValueError("Configuration settings must contain an object")
        unknown = set(values) - cls.PARAMETER_NAMES
        if strict and unknown:
            raise ValueError(f"Unknown configuration keys: {', '.join(sorted(unknown))}")
        accepted = {field.name for field in fields(cls)}
        kwargs = {key: value for key, value in values.items() if key in accepted}
        return cls(**kwargs)

    @classmethod
    def from_json(cls, source: str) -> "SimulationConfig":
        data = json.loads(source)
        if isinstance(data, dict) and "config" in data:
            data = data["config"]
        if not isinstance(data, dict):
            raise ValueError("Configuration JSON must contain an object")
        return cls.from_dict(data)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def to_json(self, *, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent, sort_keys=True)

    def replace(self, **changes: Any) -> "SimulationConfig":
        values = self.to_dict()
        values.update(changes)
        return type(self).from_dict(values)

    def validate(self) -> None:
        params = _SPEC["parameters"]
        for name, rule in params.items():
            value = getattr(self, name)
            kind = rule["type"]
            if kind == "boolean":
                if not isinstance(value, bool):
                    raise TypeError(f"{name} must be boolean")
                continue
            if kind == "enum":
                if value not in rule["options"]:
                    raise ValueError(f"{name} must be one of {rule['options']}")
                continue
            if kind == "integer":
                if isinstance(value, bool) or not isinstance(value, int):
                    raise TypeError(f"{name} must be an integer")
            elif kind == "number":
                if isinstance(value, bool) or not isinstance(value, (int, float)):
                    raise TypeError(f"{name} must be numeric")
            if isinstance(value, float) and not math.isfinite(value):
                raise ValueError(f"{name} must be finite")
            minimum = rule.get("minimum")
            maximum = rule.get("maximum")
            if minimum is not None and value < minimum:
                raise ValueError(f"{name} must be >= {minimum}")
            if maximum is not None and value > maximum:
                raise ValueError(f"{name} must be <= {maximum}")
        if self.separation_radius > self.perception:
            raise ValueError("separation_radius cannot exceed perception")


def presets() -> tuple[str, ...]:
    """Return the available browser/Python preset names."""
    return tuple(_SPEC["presets"])


def parameter_metadata() -> dict[str, dict[str, Any]]:
    """Return a deep copy of parameter metadata."""
    return json.loads(json.dumps(_SPEC["parameters"]))
