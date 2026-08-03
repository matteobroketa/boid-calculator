from boid_calculator import BoidSimulation, SimulationConfig

for alignment in (0.5, 1.0, 1.5, 2.0):
    config = SimulationConfig.preset("murmuration", count=80, alignment=alignment, seed=42)
    simulation = BoidSimulation(config, width=900, height=600)
    simulation.step(480)
    print(alignment, simulation.metrics().polarization)
