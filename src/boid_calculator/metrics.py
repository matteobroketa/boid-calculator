"""Collective movement metrics."""
from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass(frozen=True, slots=True)
class CollectiveMetrics:
    polarization: float
    mean_speed: float
    mean_neighbors: float
    mean_nearest_spacing: float

    def to_dict(self) -> dict[str, float]:
        return asdict(self)
