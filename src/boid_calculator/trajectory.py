"""Trajectory collection and export helpers."""
from __future__ import annotations

from dataclasses import dataclass, field
import csv
import json
from pathlib import Path
from typing import Iterable, Iterator, TextIO

from .engine import BoidSimulation
from .metrics import CollectiveMetrics
from .types import BoidState


@dataclass(slots=True)
class TrajectoryFrame:
    state: BoidState
    metrics: CollectiveMetrics | None = None


@dataclass(slots=True)
class Trajectory:
    frames: list[TrajectoryFrame] = field(default_factory=list)

    def __len__(self) -> int:
        return len(self.frames)

    def __iter__(self) -> Iterator[TrajectoryFrame]:
        return iter(self.frames)

    @property
    def final_state(self) -> BoidState:
        if not self.frames:
            raise ValueError("Trajectory is empty")
        return self.frames[-1].state


def collect_trajectory(
    simulation: BoidSimulation,
    steps: int,
    *,
    sample_every: int = 1,
    include_initial: bool = True,
    include_metrics: bool = True,
) -> Trajectory:
    frames: list[TrajectoryFrame] = []
    for state in simulation.iter_trajectory(steps, sample_every=sample_every, include_initial=include_initial):
        metrics = simulation.metrics() if include_metrics else None
        frames.append(TrajectoryFrame(state=state, metrics=metrics))
    return Trajectory(frames)


def _open_text_destination(destination: str | Path | TextIO):
    if hasattr(destination, "write"):
        return destination, False
    handle = Path(destination).open("w", encoding="utf-8", newline="")
    return handle, True


def write_csv(frames: Iterable[TrajectoryFrame | BoidState], destination: str | Path | TextIO) -> None:
    """Write long-form trajectory CSV with one row per boid per sampled frame."""
    handle, should_close = _open_text_destination(destination)
    try:
        writer = csv.writer(handle)
        writer.writerow(["step", "time_s", "boid", "x", "y", "vx", "vy", "speed", "neighbors"])
        for frame in frames:
            state = frame.state if isinstance(frame, TrajectoryFrame) else frame
            for index, (x, y, vx, vy, neighbors) in enumerate(
                zip(state.x, state.y, state.vx, state.vy, state.neighbor_count, strict=True)
            ):
                writer.writerow([
                    state.step_index,
                    f"{state.time:.12g}",
                    index,
                    f"{x:.12g}",
                    f"{y:.12g}",
                    f"{vx:.12g}",
                    f"{vy:.12g}",
                    f"{(vx * vx + vy * vy) ** 0.5:.12g}",
                    neighbors,
                ])
    finally:
        if should_close:
            handle.close()


def write_jsonl(frames: Iterable[TrajectoryFrame | BoidState], destination: str | Path | TextIO) -> None:
    """Write one JSON object per sampled frame."""
    handle, should_close = _open_text_destination(destination)
    try:
        for frame in frames:
            if isinstance(frame, TrajectoryFrame):
                state = frame.state
                metrics = frame.metrics.to_dict() if frame.metrics else None
            else:
                state = frame
                metrics = None
            payload = {
                "step": state.step_index,
                "time": state.time,
                "x": state.x,
                "y": state.y,
                "vx": state.vx,
                "vy": state.vy,
                "neighbors": state.neighbor_count,
                "predator": None if state.predator is None else {
                    "x": state.predator.x,
                    "y": state.predator.y,
                    "vx": state.predator.vx,
                    "vy": state.predator.vy,
                },
                "metrics": metrics,
            }
            handle.write(json.dumps(payload, separators=(",", ":")) + "\n")
    finally:
        if should_close:
            handle.close()
