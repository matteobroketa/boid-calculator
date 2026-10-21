"""Configuration and state serialization."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .config import SimulationConfig
from .types import BoidState, Obstacle, PredatorState


def load_configuration(path: str | Path) -> tuple[SimulationConfig, list[Obstacle]]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("Configuration file must contain a JSON object")
    config_data = data.get("config", data)
    config = SimulationConfig.from_dict(config_data)
    obstacle_data = data.get("obstacles", [])
    if not isinstance(obstacle_data, list):
        raise ValueError("Obstacles must be a list")
    obstacles = []
    for index, item in enumerate(obstacle_data, start=1):
        if not isinstance(item, dict) or "x" not in item or "y" not in item:
            raise ValueError(f"Obstacle {index} must contain x, y, and a positive radius")
        radius = item.get("radius", item.get("r"))
        obstacles.append(Obstacle(item["x"], item["y"], radius))
    return config, obstacles


def save_configuration(path: str | Path, config: SimulationConfig, obstacles: list[Obstacle] | None = None) -> None:
    payload = {
        "app": "boid-calculator",
        "version": 1,
        "config": config.to_dict(),
        "obstacles": [
            {"x": obstacle.x, "y": obstacle.y, "radius": obstacle.radius}
            for obstacle in (obstacles or [])
        ],
    }
    Path(path).write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def state_to_dict(state: BoidState) -> dict[str, Any]:
    return {
        "time": state.time,
        "step_index": state.step_index,
        "x": state.x,
        "y": state.y,
        "vx": state.vx,
        "vy": state.vy,
        "phase": state.phase,
        "scale": state.scale,
        "neighbor_count": state.neighbor_count,
        "predator": None if state.predator is None else {
            "x": state.predator.x,
            "y": state.predator.y,
            "vx": state.predator.vx,
            "vy": state.predator.vy,
            "phase": state.predator.phase,
        },
    }


def state_from_dict(data: dict[str, Any]) -> BoidState:
    predator_data = data.get("predator")
    predator = None if predator_data is None else PredatorState(**predator_data)
    return BoidState(
        x=list(map(float, data["x"])),
        y=list(map(float, data["y"])),
        vx=list(map(float, data["vx"])),
        vy=list(map(float, data["vy"])),
        phase=list(map(float, data.get("phase", [0.0] * len(data["x"])))),
        scale=list(map(float, data.get("scale", [1.0] * len(data["x"])))),
        neighbor_count=list(map(int, data.get("neighbor_count", [0] * len(data["x"])))),
        time=float(data.get("time", 0.0)),
        step_index=int(data.get("step_index", 0)),
        predator=predator,
    )
