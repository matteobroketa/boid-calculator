# Model equations and numerical method

The browser and Python package implement the same two-dimensional agent model. This document defines the calculations independently of either user interface.

## State

For boid `i`, the state at fixed step `t` is position `p_i = (x_i, y_i)` and velocity `v_i = (vxi, vyi)`. The browser additionally stores previous position for render interpolation. The Python package exposes state directly through `BoidState`.

## Neighbor acceptance

Candidates are obtained from the boid's spatial-hash cell and the eight adjacent cells. A candidate is accepted when:

1. It is not the current boid.
2. Its squared distance is no greater than `perception²`.
3. It is inside the directional field of view, except that `blind_separation` may admit a candidate behind the boid when it lies inside `separation_radius`.

With `topological=True`, only the `neighbor_count` nearest accepted candidates are retained. With `topological=False`, every accepted metric neighbor is used.

Toroidal displacement is used only with the `wrap` boundary. The other boundaries use ordinary Euclidean displacement.

## Radial weighting

Alignment and cohesion use a smooth radial weight based on distance. The weight transitions from strong near the separation radius to weak at the perception radius using a cubic smoothstep. This avoids a discontinuous force change when a neighbor crosses the perception boundary.

## Separation

For neighbors inside `separation_radius`, the model accumulates an inverse-distance repulsion weighted by the square of normalized proximity. The resulting direction is converted into a desired velocity of magnitude `max_speed`; the difference between desired and current velocity is multiplied by `separation`.

## Alignment

Accepted visible neighbor velocities are averaged with radial weights. The mean direction is normalized to `max_speed`. The steering difference from the current velocity is multiplied by `alignment`.

## Cohesion

Toroidal-aware relative neighbor displacements are averaged with the same radial weights. The average displacement points toward the local center. It is converted into a desired velocity of magnitude `max_speed`; the steering difference is multiplied by `cohesion`.

## Deterministic drift and flow

Organic drift and environmental flow use smooth trigonometric vector fields parameterized by position, simulation time, and seed. The vector is normalized before applying `wander × max_force` or `flow × max_force`. These fields do not consume random numbers during stepping, so the trajectory remains deterministic.

## Pointer, predator, and obstacle forces

Pointer attraction or repulsion decreases quadratically to zero at the pointer radius.

Predator avoidance decreases quadratically to zero at `2.35 × perception`.

Obstacle avoidance evaluates a look-ahead point along the heading. A boid inside an obstacle's influence region receives radial avoidance plus a lateral steering component that encourages a stable turn around the obstacle rather than a stall directly in front of it.

## Force and speed limits

All force contributions are summed and then limited to `max_force`. Velocity is updated with semi-implicit Euler integration:

```text
v(t + dt) = clamp_speed(v(t) + a(t) × dt)
p(t + dt) = p(t) + v(t + dt) × dt
```

Speed is limited to `max_speed` and maintained above `0.24 × max_speed` to prevent stationary agents from losing a heading.

The fixed step is `dt = 1 / physics_hz`. In the browser, render frames interpolate between the previous and current physics positions. Python `step()` advances exact fixed steps. `advance_real_time()` converts elapsed time through `time_scale` into a whole number of fixed updates.

## Boundaries

### Wrap

Positions crossing one edge enter from the opposite edge. Neighbor and interaction displacement uses the shortest toroidal vector.

### Steered containment

The model estimates a speed- and acceleration-dependent turn margin using current speed and approximate braking distance. Near an edge it blends the current tangent direction with an inward normal, suppresses forces that would continue outward, and reserves increasing steering authority for containment.

A final inset clamp guarantees visibility under extreme speed, insufficient steering force, abrupt resize, or imported state. The fallback removes the outward velocity component and adds an inward component; it is not an elastic bounce.

The inset incorporates `boid_size`, so that parameter can affect trajectories in containment mode even though it is primarily visual.

### Soft containment

An inward quadratic force is applied near each edge. It is part of the ordinary force sum and therefore does not guarantee that the visible boundary is never crossed.

### Bounce

The position is clamped to the boundary inset and the outward velocity component is reflected.

## Predator movement

The predator targets the nearest boid from a bounded sample, steers with its own acceleration limit, and uses the active boundary model. It moves at approximately `1.12 × max_speed` before limiting.

## Metrics

Polarization is the magnitude of the mean unit heading:

```text
P = | mean(v_i / |v_i|) |
```

It ranges from zero for globally disordered headings to one for parallel headings.

Mean speed is the arithmetic mean of scalar boid speeds. Mean neighbors is the arithmetic mean of accepted visible neighbor counts. Mean nearest spacing is a sampled average of nearest-neighbor distance using the same boundary geometry as the active simulation.

## Precision and cross-runtime comparison

The browser stores core arrays as 32-bit typed floats; Python uses native double-precision floats. Both use the same Mulberry32 initialization and equations. Runs are deterministic within each runtime, but floating-point rounding means long browser and Python trajectories are model-equivalent rather than guaranteed bit-identical.
