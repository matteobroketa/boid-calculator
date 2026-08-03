from boid_calculator import BoidSimulation, Obstacle, SimulationConfig, write_jsonl

config = SimulationConfig.preset("migration", count=100, boundary="contain", obstacle_force=3.5)
simulation = BoidSimulation(
    config,
    width=1000,
    height=650,
    obstacles=[Obstacle(500, 325, 75), Obstacle(720, 220, 45)],
)
write_jsonl(simulation.iter_trajectory(900, sample_every=15), "obstacle-course.jsonl")
