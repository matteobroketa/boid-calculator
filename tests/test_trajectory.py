import io
import json

from boid_calculator import BoidSimulation, SimulationConfig, collect_trajectory, write_csv, write_jsonl


def test_trajectory_sampling_and_final_time():
    simulation = BoidSimulation(SimulationConfig(count=20, physics_hz=120))
    trajectory = collect_trajectory(simulation, steps=20, sample_every=5)
    assert len(trajectory) == 5
    assert trajectory.final_state.step_index == 20
    assert trajectory.final_state.time == 20 / 120


def test_csv_and_jsonl_exports():
    simulation = BoidSimulation(SimulationConfig(count=20))
    trajectory = collect_trajectory(simulation, steps=2, sample_every=1)
    csv_output = io.StringIO()
    write_csv(trajectory, csv_output)
    assert csv_output.getvalue().splitlines()[0].startswith("step,time_s,boid")
    assert len(csv_output.getvalue().splitlines()) == 1 + 3 * 20

    jsonl_output = io.StringIO()
    write_jsonl(trajectory, jsonl_output)
    rows = [json.loads(line) for line in jsonl_output.getvalue().splitlines()]
    assert len(rows) == 3
    assert len(rows[-1]["x"]) == 20
    assert rows[-1]["metrics"] is not None
