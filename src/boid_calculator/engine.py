"""Deterministic boid simulation engine matching the browser model."""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Iterator

from .config import SimulationConfig
from .metrics import CollectiveMetrics
from .types import BoidState, Obstacle, PointerField, PredatorState

TAU = math.tau


def _clamp(value: float, lower: float, upper: float) -> float:
    return max(lower, min(upper, value))


def _smoothstep(lower: float, upper: float, value: float) -> float:
    if upper == lower:
        return 0.0
    t = _clamp((value - lower) / (upper - lower), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


class Mulberry32:
    """The same 32-bit PRNG used by the browser implementation."""

    __slots__ = ("state",)

    def __init__(self, seed: int) -> None:
        self.state = seed & 0xFFFFFFFF or 1

    @staticmethod
    def _imul(a: int, b: int) -> int:
        product = (a & 0xFFFFFFFF) * (b & 0xFFFFFFFF)
        return product & 0xFFFFFFFF

    def random(self) -> float:
        self.state = (self.state + 0x6D2B79F5) & 0xFFFFFFFF
        t = self.state
        t = self._imul(t ^ (t >> 15), t | 1)
        t ^= (t + self._imul(t ^ (t >> 7), t | 61)) & 0xFFFFFFFF
        t &= 0xFFFFFFFF
        return ((t ^ (t >> 14)) & 0xFFFFFFFF) / 4294967296.0

    def signed(self) -> float:
        return self.random() * 2.0 - 1.0


@dataclass(frozen=True, slots=True)
class World:
    width: float = 1440.0
    height: float = 900.0

    def __post_init__(self) -> None:
        if self.width <= 0 or self.height <= 0:
            raise ValueError("World dimensions must be positive")


class BoidSimulation:
    """Stateful fixed-step boid simulation.

    ``step()`` advances exact physics steps. ``advance_real_time()`` converts
    elapsed wall-clock time through ``time_scale`` into fixed physics steps.
    """

    def __init__(
        self,
        config: SimulationConfig | None = None,
        *,
        width: float = 1440.0,
        height: float = 900.0,
        state: BoidState | None = None,
        obstacles: list[Obstacle] | None = None,
        pointer: PointerField | None = None,
    ) -> None:
        self.config = config or SimulationConfig.defaults()
        self.world = World(width, height)
        self.obstacles = list(obstacles or [])
        self.pointer = pointer or PointerField()
        self._rng = Mulberry32(self.config.seed)
        self._cell_heads: list[int] = []
        self._next_agent: list[int] = []
        self._cols = 1
        self._rows = 1
        self._cell_size = max(20.0, self.config.perception)
        self._ax: list[float] = []
        self._ay: list[float] = []
        self._accepted_index: list[int] = []
        self._accepted_dx: list[float] = []
        self._accepted_dy: list[float] = []
        self._accepted_d2: list[float] = []
        self._accepted_visible: list[bool] = []
        self.state = state.copy() if state is not None else self._initial_state()
        if self.state.count != self.config.count:
            raise ValueError("State count must equal config.count")
        if self.state.predator is None:
            self.state.predator = self._initial_predator()
        self._allocate_buffers()
        self._constrain_after_resize()

    @property
    def dt(self) -> float:
        return 1.0 / self.config.physics_hz

    @property
    def width(self) -> float:
        return self.world.width

    @property
    def height(self) -> float:
        return self.world.height

    def _safe_inset(self, extra: float = 0.0) -> float:
        requested = 7.0 + self.config.boid_size * 5.0 + extra
        return min(max(4.0, min(self.width, self.height) * 0.24), requested)

    def _initial_predator(self) -> PredatorState:
        return PredatorState(
            x=self.width * 0.5,
            y=self.height * 0.5,
            vx=self.config.max_speed * 0.9,
            vy=0.0,
        )

    def _initial_state(self) -> BoidState:
        rng = self._rng
        count = self.config.count
        cx, cy = self.width * 0.5, self.height * 0.5
        spread = max(12.0, min(self.width, self.height) * 0.34)
        safe = self._safe_inset()
        right, bottom = max(safe, self.width - safe), max(safe, self.height - safe)
        x: list[float] = []
        y: list[float] = []
        vx: list[float] = []
        vy: list[float] = []
        phase: list[float] = []
        scale: list[float] = []
        for _ in range(count):
            angle = rng.random() * TAU
            radius = spread * math.sqrt(rng.random())
            x.append(_clamp(cx + math.cos(angle) * radius, safe, right))
            y.append(_clamp(cy + math.sin(angle) * radius, safe, bottom))
            heading = angle + math.pi * 0.5 + rng.signed() * 1.2
            speed = self.config.max_speed * (0.48 + rng.random() * 0.34)
            vx.append(math.cos(heading) * speed)
            vy.append(math.sin(heading) * speed)
            phase.append(rng.random() * TAU)
            scale.append(0.72 + rng.random() * 0.52)
        return BoidState(
            x=x,
            y=y,
            vx=vx,
            vy=vy,
            phase=phase,
            scale=scale,
            neighbor_count=[0] * count,
            predator=self._initial_predator(),
        )

    def _allocate_buffers(self) -> None:
        count = self.config.count
        self._next_agent = [-1] * count
        self._ax = [0.0] * count
        self._ay = [0.0] * count
        self._accepted_index = [0] * count
        self._accepted_dx = [0.0] * count
        self._accepted_dy = [0.0] * count
        self._accepted_d2 = [0.0] * count
        self._accepted_visible = [False] * count
        self._resize_grid()

    def _resize_grid(self) -> None:
        self._cell_size = max(20.0, self.config.perception)
        self._cols = max(1, math.ceil(self.width / self._cell_size))
        self._rows = max(1, math.ceil(self.height / self._cell_size))
        self._cell_heads = [-1] * (self._cols * self._rows)

    def reset(self, *, seed: int | None = None) -> BoidState:
        """Reset to the deterministic initial condition and return a copy."""
        if seed is not None:
            self.config = self.config.replace(seed=seed)
        self._rng = Mulberry32(self.config.seed)
        self.state = self._initial_state()
        self._allocate_buffers()
        return self.state.copy()

    def resize(self, width: float, height: float, *, scale_positions: bool = True) -> None:
        old_width, old_height = self.width, self.height
        self.world = World(width, height)
        if scale_positions:
            sx, sy = width / old_width, height / old_height
            for i in range(self.state.count):
                self.state.x[i] *= sx
                self.state.y[i] *= sy
            predator = self.state.predator
            if predator is not None:
                predator.x *= sx
                predator.y *= sy
        self._resize_grid()
        self._constrain_after_resize()

    def set_config(self, config: SimulationConfig, *, reset_if_count_changed: bool = True) -> None:
        count_changed = config.count != self.config.count
        self.config = config
        if count_changed:
            if not reset_if_count_changed:
                raise ValueError("Changing count requires reset_if_count_changed=True")
            self.reset()
        else:
            self._resize_grid()
            self._constrain_after_resize()

    def add_obstacle(self, obstacle: Obstacle) -> None:
        self.obstacles.append(obstacle)

    def clear_obstacles(self) -> None:
        self.obstacles.clear()

    def _build_grid(self) -> None:
        heads = self._cell_heads
        for i in range(len(heads)):
            heads[i] = -1
        size, cols = self._cell_size, self._cols
        for i, (x, y) in enumerate(zip(self.state.x, self.state.y, strict=True)):
            cx = min(cols - 1, max(0, int(x / size)))
            cy = min(self._rows - 1, max(0, int(y / size)))
            key = cx + cy * cols
            self._next_agent[i] = heads[key]
            heads[key] = i

    def _flow_vector(self, x: float, y: float, time_value: float, seed: int) -> tuple[float, float]:
        scalar = seed * 0.000137
        a = math.sin(y * 2.31 + time_value + scalar * 19.0) + math.cos(x * 1.73 - time_value * 0.71 + scalar * 11.0)
        b = math.cos(x * 2.07 + time_value * 0.83 - scalar * 7.0) - math.sin(y * 1.39 - time_value * 0.56 + scalar * 13.0)
        magnitude = math.hypot(a, b) or 1.0
        return a / magnitude, b / magnitude

    def step(self, steps: int = 1, *, dt: float | None = None) -> BoidState:
        """Advance one or more fixed physics steps and return the live state."""
        if steps < 0:
            raise ValueError("steps must be non-negative")
        step_dt = self.dt if dt is None else float(dt)
        if step_dt <= 0:
            raise ValueError("dt must be positive")
        for _ in range(steps):
            self._step_once(step_dt)
        return self.state

    def advance_real_time(self, seconds: float) -> int:
        """Advance elapsed real time using ``time_scale`` and return step count."""
        if seconds < 0:
            raise ValueError("seconds must be non-negative")
        steps = int(round(seconds * self.config.time_scale * self.config.physics_hz))
        self.step(steps)
        return steps

    def _step_once(self, dt: float) -> None:
        self._build_grid()
        c = self.config
        state = self.state
        n = state.count
        xs, ys, vxs, vys = state.x, state.y, state.vx, state.vy
        ax, ay = self._ax, self._ay
        wrap = c.boundary == "wrap"
        contain = c.boundary == "contain"
        half_width, half_height = self.width * 0.5, self.height * 0.5
        perception2 = c.perception * c.perception
        separation_radius = min(c.separation_radius, c.perception)
        separation2 = separation_radius * separation_radius
        full_fov = c.fov >= 359.0
        cos_fov = -1.0 if full_fov else math.cos(math.radians(c.fov * 0.5))
        topological_limit = min(n - 1, c.neighbor_count)
        safe = self._safe_inset()
        min_dimension = min(self.width, self.height)

        for i in range(n):
            x, y, vx, vy = xs[i], ys[i], vxs[i], vys[i]
            speed = math.hypot(vx, vy) or 1.0
            hx, hy = vx / speed, vy / speed
            cell_x = min(self._cols - 1, max(0, int(x / self._cell_size)))
            cell_y = min(self._rows - 1, max(0, int(y / self._cell_size)))
            accepted_count = 0
            visited_keys: list[int] = []

            for offset_y in (-1, 0, 1):
                for offset_x in (-1, 0, 1):
                    gx, gy = cell_x + offset_x, cell_y + offset_y
                    if wrap:
                        gx %= self._cols
                        gy %= self._rows
                    elif gx < 0 or gy < 0 or gx >= self._cols or gy >= self._rows:
                        continue
                    key = gx + gy * self._cols
                    if key in visited_keys:
                        continue
                    visited_keys.append(key)
                    j = self._cell_heads[key]
                    while j != -1:
                        if j != i:
                            dx, dy = xs[j] - x, ys[j] - y
                            if wrap:
                                if dx > half_width:
                                    dx -= self.width
                                elif dx < -half_width:
                                    dx += self.width
                                if dy > half_height:
                                    dy -= self.height
                                elif dy < -half_height:
                                    dy += self.height
                            d2 = dx * dx + dy * dy
                            if 1e-8 < d2 <= perception2:
                                visible = True
                                if not full_fov:
                                    visible = dx * hx + dy * hy >= cos_fov * math.sqrt(d2)
                                if visible or (c.blind_separation and d2 < separation2):
                                    if c.topological:
                                        if accepted_count < topological_limit:
                                            position = accepted_count
                                            accepted_count += 1
                                        elif d2 < self._accepted_d2[topological_limit - 1]:
                                            position = topological_limit - 1
                                        else:
                                            position = -1
                                        while position > 0 and d2 < self._accepted_d2[position - 1]:
                                            self._accepted_index[position] = self._accepted_index[position - 1]
                                            self._accepted_dx[position] = self._accepted_dx[position - 1]
                                            self._accepted_dy[position] = self._accepted_dy[position - 1]
                                            self._accepted_d2[position] = self._accepted_d2[position - 1]
                                            self._accepted_visible[position] = self._accepted_visible[position - 1]
                                            position -= 1
                                    else:
                                        position = accepted_count
                                        accepted_count += 1
                                    if position >= 0:
                                        self._accepted_index[position] = j
                                        self._accepted_dx[position] = dx
                                        self._accepted_dy[position] = dy
                                        self._accepted_d2[position] = d2
                                        self._accepted_visible[position] = visible
                        j = self._next_agent[j]

            sx = sy = separation_weight = 0.0
            avx = avy = alignment_weight = 0.0
            cdx = cdy = cohesion_weight = 0.0
            visible_count = 0
            for index in range(accepted_count):
                dx = self._accepted_dx[index]
                dy = self._accepted_dy[index]
                d2 = self._accepted_d2[index]
                distance = math.sqrt(d2)
                radial = 1.0 - _smoothstep(separation_radius, c.perception, distance)
                if d2 < separation2:
                    weight = 1.0 - distance / max(separation_radius, 0.001)
                    inverse = 1.0 / max(distance, 0.001)
                    squared_weight = weight * weight
                    sx -= dx * inverse * squared_weight
                    sy -= dy * inverse * squared_weight
                    separation_weight += weight
                if self._accepted_visible[index]:
                    weight = 0.15 + radial * 0.85
                    neighbor = self._accepted_index[index]
                    avx += vxs[neighbor] * weight
                    avy += vys[neighbor] * weight
                    cdx += dx * weight
                    cdy += dy * weight
                    alignment_weight += weight
                    cohesion_weight += weight
                    visible_count += 1

            fx = fy = 0.0
            if separation_weight > 0:
                dx, dy = sx / separation_weight, sy / separation_weight
                magnitude = math.hypot(dx, dy)
                if magnitude > 1e-9:
                    fx += (dx / magnitude * c.max_speed - vx) * c.separation
                    fy += (dy / magnitude * c.max_speed - vy) * c.separation
            if alignment_weight > 0:
                avx /= alignment_weight
                avy /= alignment_weight
                magnitude = math.hypot(avx, avy) or 1.0
                fx += (avx / magnitude * c.max_speed - vx) * c.alignment
                fy += (avy / magnitude * c.max_speed - vy) * c.alignment
            if cohesion_weight > 0:
                dx, dy = cdx / cohesion_weight, cdy / cohesion_weight
                magnitude = math.hypot(dx, dy)
                if magnitude > 1e-9:
                    fx += (dx / magnitude * c.max_speed - vx) * c.cohesion
                    fy += (dy / magnitude * c.max_speed - vy) * c.cohesion

            if c.wander > 0:
                flow_x, flow_y = self._flow_vector(x * 0.006, y * 0.006, state.time * 0.33 + i * 0.00091, c.seed)
                fx += flow_x * c.max_force * c.wander
                fy += flow_y * c.max_force * c.wander
            if c.flow > 0:
                flow_x, flow_y = self._flow_vector(x * 0.0034, y * 0.0034, state.time * 0.12, c.seed + 91)
                fx += flow_x * c.max_force * c.flow
                fy += flow_y * c.max_force * c.flow

            if self.pointer.active:
                dx, dy = self.pointer.x - x, self.pointer.y - y
                if wrap:
                    if dx > half_width:
                        dx -= self.width
                    elif dx < -half_width:
                        dx += self.width
                    if dy > half_height:
                        dy -= self.height
                    elif dy < -half_height:
                        dy += self.height
                distance = math.hypot(dx, dy)
                if 0.001 < distance < self.pointer.radius:
                    force = (1.0 - distance / self.pointer.radius) ** 2 * c.max_force * 4.2
                    force *= -1.0 if self.pointer.repel else 1.0
                    fx += dx / distance * force
                    fy += dy / distance * force

            predator = state.predator
            if c.predator and predator is not None:
                dx, dy = x - predator.x, y - predator.y
                if wrap:
                    if dx > half_width:
                        dx -= self.width
                    elif dx < -half_width:
                        dx += self.width
                    if dy > half_height:
                        dy -= self.height
                    elif dy < -half_height:
                        dy += self.height
                distance = math.hypot(dx, dy)
                fear_radius = c.perception * 2.35
                if 0.001 < distance < fear_radius:
                    force = (1.0 - distance / fear_radius) ** 2 * c.max_force * c.predator_force
                    fx += dx / distance * force
                    fy += dy / distance * force

            if c.obstacle_force > 0 and self.obstacles:
                look_ahead = _clamp(speed * 0.42, 24.0, 90.0)
                ahead_x, ahead_y = x + hx * look_ahead, y + hy * look_ahead
                for obstacle in self.obstacles:
                    dx, dy = ahead_x - obstacle.x, ahead_y - obstacle.y
                    if wrap:
                        if dx > half_width:
                            dx -= self.width
                        elif dx < -half_width:
                            dx += self.width
                        if dy > half_height:
                            dy -= self.height
                        elif dy < -half_height:
                            dy += self.height
                    distance = math.hypot(dx, dy)
                    influence = obstacle.radius + 42.0
                    if 0.001 < distance < influence:
                        force = (1.0 - distance / influence) ** 2 * c.max_force * c.obstacle_force
                        fx += dx / distance * force
                        fy += dy / distance * force
                        side = 1.0 if hx * dy - hy * dx >= 0 else -1.0
                        fx += -hy * side * force * 0.45
                        fy += hx * side * force * 0.45

            if c.boundary == "soft":
                margin = min(180.0, min_dimension * 0.22)
                edge_force = c.max_force * 2.4
                if x < margin:
                    fx += edge_force * (1.0 - x / margin) ** 2
                if x > self.width - margin:
                    fx -= edge_force * (1.0 - (self.width - x) / margin) ** 2
                if y < margin:
                    fy += edge_force * (1.0 - y / margin) ** 2
                if y > self.height - margin:
                    fy -= edge_force * (1.0 - (self.height - y) / margin) ** 2
            elif contain:
                braking = speed * speed / max(2.0, 2.0 * c.max_force)
                margin = _clamp(speed * 0.55 + braking + safe * 2.0, 52.0, min_dimension * 0.36)
                normal_x = normal_y = threat = 0.0
                distances = (x - safe, self.width - safe - x, y - safe, self.height - safe - y)
                if distances[0] < margin:
                    amount = _clamp(1.0 - distances[0] / margin, 0.0, 1.0) ** 2
                    normal_x += amount
                    threat = max(threat, amount)
                if distances[1] < margin:
                    amount = _clamp(1.0 - distances[1] / margin, 0.0, 1.0) ** 2
                    normal_x -= amount
                    threat = max(threat, amount)
                if distances[2] < margin:
                    amount = _clamp(1.0 - distances[2] / margin, 0.0, 1.0) ** 2
                    normal_y += amount
                    threat = max(threat, amount)
                if distances[3] < margin:
                    amount = _clamp(1.0 - distances[3] / margin, 0.0, 1.0) ** 2
                    normal_y -= amount
                    threat = max(threat, amount)
                normal_magnitude = math.hypot(normal_x, normal_y)
                if normal_magnitude > 1e-8:
                    normal_x /= normal_magnitude
                    normal_y /= normal_magnitude
                    outward_force = fx * normal_x + fy * normal_y
                    if outward_force < 0:
                        fx -= normal_x * outward_force * threat
                        fy -= normal_y * outward_force * threat
                    forward_inward = hx * normal_x + hy * normal_y
                    tangent_x = hx - normal_x * forward_inward
                    tangent_y = hy - normal_y * forward_inward
                    tangent_magnitude = math.hypot(tangent_x, tangent_y)
                    if tangent_magnitude > 1e-6:
                        tangent_x /= tangent_magnitude
                        tangent_y /= tangent_magnitude
                    turn_blend = 0.28 + threat * 0.72
                    desired_x = normal_x * turn_blend + tangent_x * (1.0 - turn_blend) * 0.86
                    desired_y = normal_y * turn_blend + tangent_y * (1.0 - turn_blend) * 0.86
                    desired_magnitude = math.hypot(desired_x, desired_y) or 1.0
                    desired_x = desired_x / desired_magnitude * c.max_speed
                    desired_y = desired_y / desired_magnitude * c.max_speed
                    gain = 1.05 + threat * 2.65
                    preserve = 1.0 - threat * 0.78
                    fx = fx * preserve + (desired_x - vx) * gain
                    fy = fy * preserve + (desired_y - vy) * gain

            force_magnitude = math.hypot(fx, fy)
            if force_magnitude > c.max_force:
                fx = fx / force_magnitude * c.max_force
                fy = fy / force_magnitude * c.max_force
            ax[i], ay[i] = fx, fy
            state.neighbor_count[i] = visible_count

        minimum_speed = c.max_speed * 0.24
        for i in range(n):
            vx = vxs[i] + ax[i] * dt
            vy = vys[i] + ay[i] * dt
            speed = math.hypot(vx, vy)
            if speed > c.max_speed:
                vx = vx / speed * c.max_speed
                vy = vy / speed * c.max_speed
                speed = c.max_speed
            elif speed < minimum_speed:
                multiplier = minimum_speed / max(speed, 0.0001)
                vx *= multiplier
                vy *= multiplier
                speed = minimum_speed
            x, y = xs[i] + vx * dt, ys[i] + vy * dt
            if wrap:
                x %= self.width
                y %= self.height
            elif c.boundary == "bounce":
                if x < safe:
                    x, vx = safe, abs(vx)
                elif x > self.width - safe:
                    x, vx = self.width - safe, -abs(vx)
                if y < safe:
                    y, vy = safe, abs(vy)
                elif y > self.height - safe:
                    y, vy = self.height - safe, -abs(vy)
            elif contain:
                inward = minimum_speed * 0.28
                if x < safe:
                    x, vx = safe, max(vx, inward)
                elif x > self.width - safe:
                    x, vx = self.width - safe, min(vx, -inward)
                if y < safe:
                    y, vy = safe, max(vy, inward)
                elif y > self.height - safe:
                    y, vy = self.height - safe, min(vy, -inward)
            else:
                x = _clamp(x, -20.0, self.width + 20.0)
                y = _clamp(y, -20.0, self.height + 20.0)
            xs[i], ys[i], vxs[i], vys[i] = x, y, vx, vy
            state.phase[i] += dt * (7.0 + speed * 0.035)

        if c.predator and state.predator is not None:
            self._step_predator(dt)
        state.time += dt
        state.step_index += 1

    def _step_predator(self, dt: float) -> None:
        c, state = self.config, self.state
        predator = state.predator
        if predator is None:
            return
        wrap = c.boundary == "wrap"
        contain = c.boundary == "contain"
        half_width, half_height = self.width * 0.5, self.height * 0.5
        best_index, best_distance2 = -1, math.inf
        sample_step = max(1, state.count // 180)
        for i in range(0, state.count, sample_step):
            dx, dy = state.x[i] - predator.x, state.y[i] - predator.y
            if wrap:
                if dx > half_width:
                    dx -= self.width
                elif dx < -half_width:
                    dx += self.width
                if dy > half_height:
                    dy -= self.height
                elif dy < -half_height:
                    dy += self.height
            distance2 = dx * dx + dy * dy
            if distance2 < best_distance2:
                best_index, best_distance2 = i, distance2
        fx = fy = 0.0
        if best_index >= 0:
            dx, dy = state.x[best_index] - predator.x, state.y[best_index] - predator.y
            if wrap:
                if dx > half_width:
                    dx -= self.width
                elif dx < -half_width:
                    dx += self.width
                if dy > half_height:
                    dy -= self.height
                elif dy < -half_height:
                    dy += self.height
            magnitude = math.hypot(dx, dy) or 1.0
            desired = c.max_speed * 1.12
            fx = dx / magnitude * desired - predator.vx
            fy = dy / magnitude * desired - predator.vy
        if contain:
            speed = math.hypot(predator.vx, predator.vy) or 1.0
            safe = self._safe_inset(8.0)
            margin = _clamp(speed * 0.65 + speed * speed / max(2.0, 2.0 * c.max_force), 70.0, min(self.width, self.height) * 0.4)
            normal_x = normal_y = threat = 0.0
            distances = (predator.x - safe, self.width - safe - predator.x, predator.y - safe, self.height - safe - predator.y)
            if distances[0] < margin:
                amount = _clamp(1.0 - distances[0] / margin, 0.0, 1.0) ** 2
                normal_x += amount; threat = max(threat, amount)
            if distances[1] < margin:
                amount = _clamp(1.0 - distances[1] / margin, 0.0, 1.0) ** 2
                normal_x -= amount; threat = max(threat, amount)
            if distances[2] < margin:
                amount = _clamp(1.0 - distances[2] / margin, 0.0, 1.0) ** 2
                normal_y += amount; threat = max(threat, amount)
            if distances[3] < margin:
                amount = _clamp(1.0 - distances[3] / margin, 0.0, 1.0) ** 2
                normal_y -= amount; threat = max(threat, amount)
            magnitude = math.hypot(normal_x, normal_y)
            if magnitude > 1e-6:
                normal_x /= magnitude; normal_y /= magnitude
                desired = c.max_speed * 1.05
                fx = fx * (1.0 - threat * 0.8) + (normal_x * desired - predator.vx) * (1.1 + threat * 2.4)
                fy = fy * (1.0 - threat * 0.8) + (normal_y * desired - predator.vy) * (1.1 + threat * 2.4)
        force = math.hypot(fx, fy)
        limit = c.max_force * 0.72
        if force > limit:
            fx, fy = fx / force * limit, fy / force * limit
        predator.vx += fx * dt
        predator.vy += fy * dt
        predator.x += predator.vx * dt
        predator.y += predator.vy * dt
        if wrap:
            predator.x %= self.width
            predator.y %= self.height
        elif contain:
            safe = self._safe_inset(8.0)
            inward = c.max_speed * 0.08
            if predator.x < safe:
                predator.x, predator.vx = safe, max(predator.vx, inward)
            elif predator.x > self.width - safe:
                predator.x, predator.vx = self.width - safe, min(predator.vx, -inward)
            if predator.y < safe:
                predator.y, predator.vy = safe, max(predator.vy, inward)
            elif predator.y > self.height - safe:
                predator.y, predator.vy = self.height - safe, min(predator.vy, -inward)
        else:
            if predator.x < 0 or predator.x > self.width:
                predator.vx *= -1
            if predator.y < 0 or predator.y > self.height:
                predator.vy *= -1
            predator.x = _clamp(predator.x, 0.0, self.width)
            predator.y = _clamp(predator.y, 0.0, self.height)
        predator.phase += dt * 9.0

    def _constrain_after_resize(self) -> None:
        if self.config.boundary != "contain":
            return
        safe = self._safe_inset()
        right, bottom = max(safe, self.width - safe), max(safe, self.height - safe)
        for i in range(self.state.count):
            original_x, original_y = self.state.x[i], self.state.y[i]
            self.state.x[i] = _clamp(original_x, safe, right)
            self.state.y[i] = _clamp(original_y, safe, bottom)
            if original_x != self.state.x[i]:
                self.state.vx[i] = abs(self.state.vx[i]) if self.state.x[i] == safe else -abs(self.state.vx[i])
            if original_y != self.state.y[i]:
                self.state.vy[i] = abs(self.state.vy[i]) if self.state.y[i] == safe else -abs(self.state.vy[i])
        predator = self.state.predator
        if predator is not None:
            predator.x = _clamp(predator.x, safe, right)
            predator.y = _clamp(predator.y, safe, bottom)

    def metrics(self, *, spacing_sample_limit: int = 180) -> CollectiveMetrics:
        """Calculate collective order, speed, neighbor count, and spacing."""
        self._build_grid()
        state = self.state
        heading_x = heading_y = speed_sum = neighbor_sum = 0.0
        for vx, vy, neighbors in zip(state.vx, state.vy, state.neighbor_count, strict=True):
            speed = math.hypot(vx, vy) or 1.0
            heading_x += vx / speed
            heading_y += vy / speed
            speed_sum += speed
            neighbor_sum += neighbors
        sample_step = max(1, state.count // max(1, spacing_sample_limit))
        spacing_sum = 0.0
        spacing_count = 0
        wrap = self.config.boundary == "wrap"
        half_width, half_height = self.width * 0.5, self.height * 0.5
        for i in range(0, state.count, sample_step):
            nearest = math.inf
            x, y = state.x[i], state.y[i]
            cx = min(self._cols - 1, max(0, int(x / self._cell_size)))
            cy = min(self._rows - 1, max(0, int(y / self._cell_size)))
            visited: set[int] = set()
            for oy in (-1, 0, 1):
                for ox in (-1, 0, 1):
                    gx, gy = cx + ox, cy + oy
                    if wrap:
                        gx %= self._cols; gy %= self._rows
                    elif gx < 0 or gy < 0 or gx >= self._cols or gy >= self._rows:
                        continue
                    key = gx + gy * self._cols
                    if key in visited:
                        continue
                    visited.add(key)
                    j = self._cell_heads[key]
                    while j != -1:
                        if j != i:
                            dx, dy = state.x[j] - x, state.y[j] - y
                            if wrap:
                                if dx > half_width:
                                    dx -= self.width
                                elif dx < -half_width:
                                    dx += self.width
                                if dy > half_height:
                                    dy -= self.height
                                elif dy < -half_height:
                                    dy += self.height
                            distance2 = dx * dx + dy * dy
                            if 1e-8 < distance2 < nearest:
                                nearest = distance2
                        j = self._next_agent[j]
            if nearest < math.inf:
                spacing_sum += math.sqrt(nearest)
                spacing_count += 1
        count = state.count
        return CollectiveMetrics(
            polarization=math.hypot(heading_x, heading_y) / count,
            mean_speed=speed_sum / count,
            mean_neighbors=neighbor_sum / count,
            mean_nearest_spacing=spacing_sum / spacing_count if spacing_count else 0.0,
        )

    def iter_trajectory(
        self,
        steps: int,
        *,
        sample_every: int = 1,
        include_initial: bool = True,
    ) -> Iterator[BoidState]:
        """Yield immutable-by-convention state copies at requested step intervals."""
        if steps < 0:
            raise ValueError("steps must be non-negative")
        if sample_every < 1:
            raise ValueError("sample_every must be at least 1")
        if include_initial:
            yield self.state.copy()
        for index in range(1, steps + 1):
            self.step()
            if index % sample_every == 0 or index == steps:
                yield self.state.copy()
