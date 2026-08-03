from boid_calculator import BoidSimulation, SimulationConfig


def test_same_seed_same_trajectory():
    config = SimulationConfig.preset("murmuration", count=40, seed=1234)
    first = BoidSimulation(config, width=800, height=500)
    second = BoidSimulation(config, width=800, height=500)
    first.step(80)
    second.step(80)
    assert first.state.x == second.state.x
    assert first.state.y == second.state.y
    assert first.state.vx == second.state.vx
    assert first.state.vy == second.state.vy


def test_different_seed_changes_initial_state():
    first = BoidSimulation(SimulationConfig(count=20, seed=1))
    second = BoidSimulation(SimulationConfig(count=20, seed=2))
    assert first.state.x != second.state.x
