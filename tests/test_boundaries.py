from boid_calculator import BoidSimulation, SimulationConfig


def test_containment_never_crosses_visible_inset():
    config = SimulationConfig(
        count=40,
        seed=9,
        boundary="contain",
        max_speed=240,
        max_force=10,
        physics_hz=60,
    )
    simulation = BoidSimulation(config, width=500, height=320)
    simulation.step(900)
    safe = min(max(4.0, min(500, 320) * 0.24), 7 + config.boid_size * 5)
    assert min(simulation.state.x) >= safe
    assert max(simulation.state.x) <= 500 - safe
    assert min(simulation.state.y) >= safe
    assert max(simulation.state.y) <= 320 - safe


def test_wrap_remains_in_world():
    config = SimulationConfig(count=25, boundary="wrap", max_speed=240, max_force=10)
    simulation = BoidSimulation(config, width=300, height=180)
    simulation.step(500)
    assert all(0 <= value < 300 for value in simulation.state.x)
    assert all(0 <= value < 180 for value in simulation.state.y)


def test_topological_neighbor_limit():
    config = SimulationConfig(count=70, neighbor_count=5, topological=True, fov=360)
    simulation = BoidSimulation(config, width=400, height=300)
    simulation.step()
    assert max(simulation.state.neighbor_count) <= 5
