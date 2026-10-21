"""Public state and interaction types."""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Iterable


@dataclass(slots=True)
class Obstacle:
    x: float
    y: float
    radius: float

    def __post_init__(self) -> None:
        for name in ("x", "y", "radius"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise TypeError(f"Obstacle {name} must be numeric")
            if isinstance(value, float) and not math.isfinite(value):
                raise ValueError(f"Obstacle {name} must be finite")
        if self.radius <= 0:
            raise ValueError("Obstacle radius must be positive")


@dataclass(slots=True)
class PointerField:
    x: float = 0.0
    y: float = 0.0
    radius: float = 180.0
    active: bool = False
    repel: bool = False

    def __post_init__(self) -> None:
        if self.radius <= 0:
            raise ValueError("Pointer radius must be positive")


@dataclass(slots=True)
class PredatorState:
    x: float
    y: float
    vx: float
    vy: float
    phase: float = 0.0

    def copy(self) -> "PredatorState":
        return PredatorState(self.x, self.y, self.vx, self.vy, self.phase)


@dataclass(slots=True)
class BoidState:
    """Complete mutable simulation state."""

    x: list[float]
    y: list[float]
    vx: list[float]
    vy: list[float]
    phase: list[float]
    scale: list[float]
    neighbor_count: list[int]
    time: float = 0.0
    step_index: int = 0
    predator: PredatorState | None = None

    def __post_init__(self) -> None:
        lengths = {len(self.x), len(self.y), len(self.vx), len(self.vy), len(self.phase), len(self.scale), len(self.neighbor_count)}
        if len(lengths) != 1:
            raise ValueError("All per-boid state arrays must have equal length")

    @property
    def count(self) -> int:
        return len(self.x)

    def copy(self) -> "BoidState":
        return BoidState(
            x=self.x.copy(), y=self.y.copy(), vx=self.vx.copy(), vy=self.vy.copy(),
            phase=self.phase.copy(), scale=self.scale.copy(), neighbor_count=self.neighbor_count.copy(),
            time=self.time, step_index=self.step_index,
            predator=self.predator.copy() if self.predator is not None else None,
        )

    @classmethod
    def from_rows(cls, rows: Iterable[tuple[float, float, float, float]]) -> "BoidState":
        values = list(rows)
        return cls(
            x=[row[0] for row in values], y=[row[1] for row in values],
            vx=[row[2] for row in values], vy=[row[3] for row in values],
            phase=[0.0] * len(values), scale=[1.0] * len(values), neighbor_count=[0] * len(values),
        )
