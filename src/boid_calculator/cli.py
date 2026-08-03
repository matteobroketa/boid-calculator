"""Command line interface for boid-calculator."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from .config import SimulationConfig, load_model_spec, parameter_metadata, presets
from .engine import BoidSimulation
from .io import load_configuration, save_configuration
from .trajectory import TrajectoryFrame, write_csv, write_jsonl


def _config_from_args(args: argparse.Namespace) -> tuple[SimulationConfig, list]:
    if args.config:
        config, obstacles = load_configuration(args.config)
    else:
        config = SimulationConfig.preset(args.preset) if args.preset else SimulationConfig.defaults()
        obstacles = []
    changes = {}
    for name in SimulationConfig.PARAMETER_NAMES:
        value = getattr(args, name, None)
        if value is not None:
            changes[name] = value
    if changes:
        config = config.replace(**changes)
    return config, obstacles


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="boid-calculator", description="Deterministic boid trajectory calculator")
    parser.add_argument("--version", action="version", version="%(prog)s 1.0.0")
    subparsers = parser.add_subparsers(dest="command", required=True)

    simulate = subparsers.add_parser("simulate", help="Generate a trajectory")
    simulate.add_argument("--config", type=Path, help="Browser/Python configuration JSON")
    simulate.add_argument("--preset", choices=presets(), help="Start from a named preset")
    simulate.add_argument("--steps", type=int, default=1200, help="Physics steps to calculate")
    simulate.add_argument("--sample-every", type=int, default=1, help="Record every Nth step")
    simulate.add_argument("--width", type=float, default=1440.0)
    simulate.add_argument("--height", type=float, default=900.0)
    simulate.add_argument("--output", type=Path, required=True)
    simulate.add_argument("--format", choices=("csv", "jsonl"), default="csv")
    simulate.add_argument("--metrics", action="store_true", help="Include collective metrics in JSONL output")
    simulate.add_argument("--count", type=int)
    simulate.add_argument("--seed", type=int)
    simulate.add_argument("--physics-hz", dest="physics_hz", type=int)
    simulate.add_argument("--boundary", choices=("wrap", "contain", "soft", "bounce"))
    simulate.add_argument("--separation", type=float)
    simulate.add_argument("--alignment", type=float)
    simulate.add_argument("--cohesion", type=float)
    simulate.add_argument("--wander", type=float)
    simulate.add_argument("--max-speed", dest="max_speed", type=float)
    simulate.add_argument("--max-force", dest="max_force", type=float)
    simulate.add_argument("--perception", type=float)
    simulate.add_argument("--separation-radius", dest="separation_radius", type=float)
    simulate.add_argument("--fov", type=float)
    simulate.add_argument("--neighbor-count", dest="neighbor_count", type=int)
    simulate.add_argument("--flow", type=float)
    simulate.add_argument("--obstacle-force", dest="obstacle_force", type=float)
    simulate.add_argument("--predator-force", dest="predator_force", type=float)
    simulate.add_argument("--predator", action="store_true", default=None)
    simulate.add_argument("--metric-neighbors", dest="topological", action="store_false", default=None, help="Use all metric neighbors instead of nearest-neighbor topology")

    parameters = subparsers.add_parser("parameters", help="Print the parameter specification")
    parameters.add_argument("--json", action="store_true", help="Print machine-readable JSON")

    preset_parser = subparsers.add_parser("presets", help="List presets or export one")
    preset_parser.add_argument("name", nargs="?", choices=presets())
    preset_parser.add_argument("--output", type=Path)

    schema = subparsers.add_parser("schema", help="Print the complete shared model specification")
    schema.add_argument("--output", type=Path)
    return parser


def command_simulate(args: argparse.Namespace) -> int:
    config, obstacles = _config_from_args(args)
    simulation = BoidSimulation(config, width=args.width, height=args.height, obstacles=obstacles)

    def frames():
        for state in simulation.iter_trajectory(args.steps, sample_every=args.sample_every, include_initial=True):
            yield TrajectoryFrame(state=state, metrics=simulation.metrics() if args.metrics else None)

    if args.format == "csv":
        write_csv(frames(), args.output)
    else:
        write_jsonl(frames(), args.output)
    final_metrics = simulation.metrics()
    print(json.dumps({
        "output": str(args.output),
        "steps": args.steps,
        "samples": 1 + args.steps // args.sample_every + (1 if args.steps % args.sample_every else 0),
        "final_metrics": final_metrics.to_dict(),
    }, indent=2))
    return 0


def command_parameters(args: argparse.Namespace) -> int:
    metadata = parameter_metadata()
    if args.json:
        print(json.dumps(metadata, indent=2))
        return 0
    for name, item in metadata.items():
        default = item["default"]
        suffix = f" {item.get('unit', '')}".rstrip()
        print(f"{name:22} {str(default):>10}{suffix:8}  {item['description']}")
    return 0


def command_presets(args: argparse.Namespace) -> int:
    if args.name is None:
        print("\n".join(presets()))
        return 0
    config = SimulationConfig.preset(args.name)
    if args.output:
        save_configuration(args.output, config)
    else:
        print(config.to_json())
    return 0


def command_schema(args: argparse.Namespace) -> int:
    content = json.dumps(load_model_spec(), indent=2, ensure_ascii=False) + "\n"
    if args.output:
        args.output.write_text(content, encoding="utf-8")
    else:
        sys.stdout.write(content)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    handlers = {
        "simulate": command_simulate,
        "parameters": command_parameters,
        "presets": command_presets,
        "schema": command_schema,
    }
    return handlers[args.command](args)


if __name__ == "__main__":
    raise SystemExit(main())
