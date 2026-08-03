from boid_calculator import BoidSimulation, SimulationConfig, collect_trajectory, write_csv

config = SimulationConfig.preset("murmuration", count=120, seed=2026, boundary="contain")
simulation = BoidSimulation(config, width=1280, height=720)
trajectory = collect_trajectory(simulation, steps=600, sample_every=10)
write_csv(trajectory, "murmuration.csv")
print(trajectory.final_state.time, simulation.metrics())
