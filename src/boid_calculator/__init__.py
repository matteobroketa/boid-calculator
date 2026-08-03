"""Browser-matched deterministic boid simulation and trajectory tools."""
from .config import SimulationConfig, load_model_spec, parameter_metadata, presets
from .engine import BoidSimulation, Mulberry32, World
from .io import load_configuration, save_configuration, state_from_dict, state_to_dict
from .metrics import CollectiveMetrics
from .trajectory import Trajectory, TrajectoryFrame, collect_trajectory, write_csv, write_jsonl
from .types import BoidState, Obstacle, PointerField, PredatorState

__all__ = [
    "BoidSimulation",
    "BoidState",
    "CollectiveMetrics",
    "Mulberry32",
    "Obstacle",
    "PointerField",
    "PredatorState",
    "SimulationConfig",
    "Trajectory",
    "TrajectoryFrame",
    "World",
    "collect_trajectory",
    "load_configuration",
    "load_model_spec",
    "parameter_metadata",
    "presets",
    "save_configuration",
    "state_from_dict",
    "state_to_dict",
    "write_csv",
    "write_jsonl",
]

__version__ = "1.0.0"
