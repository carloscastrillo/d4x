"""Simulate a finite differential-drive disk with ideal range sensors."""

import math
import random
from dataclasses import dataclass

Action = tuple[float, float]


@dataclass(frozen=True)
class Config:
    arena_m: float = 6.0
    radius_m: float = 0.12
    wheel_base_m: float = 0.25
    wheel_speed_m_s: float = 0.6
    dt_s: float = 0.1
    max_steps: int = 400
    energy_j: float = 60.0
    idle_w: float = 0.2
    drive_w_per_m_s: float = 1.5
    range_m: float = 2.0

    def __post_init__(self) -> None:
        values = (
            self.arena_m,
            self.radius_m,
            self.wheel_base_m,
            self.wheel_speed_m_s,
            self.dt_s,
            self.energy_j,
            self.idle_w,
            self.drive_w_per_m_s,
            self.range_m,
        )
        if any(not math.isfinite(v) or v <= 0 for v in values):
            raise ValueError("Physical parameters must be finite and positive")
        if type(self.max_steps) is not int or self.max_steps <= 0:
            raise ValueError("max_steps must be a positive integer")
        if self.arena_m < 4 or self.radius_m >= 0.5:
            raise ValueError("Scene generator requires arena >= 4 m and radius < 0.5 m")


@dataclass(frozen=True)
class Circle:
    x: float
    y: float
    radius: float


@dataclass(frozen=True)
class Observation:
    time_s: float
    ranges_m: tuple[float, float, float]
    energy_fraction: float


@dataclass(frozen=True)
class Step:
    observation: Observation
    proposed: Action
    executed: Action
    safety: str
    collision: bool
    distance_m: float
    energy_used_j: float
    terminated: bool
    truncated: bool
    reason: str


def segment_distance(x: float, y: float, nx: float, ny: float, cx: float, cy: float) -> float:
    """Calculate the distance from a point to a closed segment."""
    dx, dy = nx - x, ny - y
    length_sq = dx * dx + dy * dy
    fraction = max(0.0, min(1.0, ((cx - x) * dx + (cy - y) * dy) / length_sq)) if length_sq else 0.0
    return math.hypot(cx - x - fraction * dx, cy - y - fraction * dy)


class GroundEnv:
    """Integrate ideal kinematics; expose truth only to the experiment runner."""

    def __init__(self, config: Config = Config()) -> None:
        self.config = config
        self.done = True
        self.x = self.y = self.theta = self.time_s = 0.0
        self.energy = config.energy_j
        self.steps = 0
        self.obstacles: tuple[Circle, ...] = ()

    def reset(self, *, seed: int) -> Observation:
        rng = random.Random(seed)
        self.x = self.y = 0.75
        self.theta = rng.uniform(-math.pi, math.pi)
        obstacles: list[Circle] = []
        for _ in range(200):
            candidate = Circle(
                rng.uniform(1, self.config.arena_m - 1),
                rng.uniform(1, self.config.arena_m - 1),
                rng.uniform(0.25, 0.5),
            )
            if math.hypot(candidate.x - self.x, candidate.y - self.y) < candidate.radius + 0.8:
                continue
            if any(
                math.hypot(candidate.x - o.x, candidate.y - o.y) < candidate.radius + o.radius + 0.2
                for o in obstacles
            ):
                continue
            obstacles.append(candidate)
            if len(obstacles) == 4:
                break
        if len(obstacles) != 4:
            raise RuntimeError("Could not generate a valid scene within 200 attempts")
        self.obstacles = tuple(obstacles)
        self.time_s = 0.0
        self.steps = 0
        self.energy = self.config.energy_j
        self.done = False
        return self.observe()

    def observe(self) -> Observation:
        ranges = (self.range_at(-math.pi / 4), self.range_at(0), self.range_at(math.pi / 4))
        return Observation(self.time_s, ranges, self.energy / self.config.energy_j)

    def range_at(self, offset: float) -> float:
        """Measure an ideal ray at a body-relative angle in radians."""
        dx, dy = math.cos(self.theta + offset), math.sin(self.theta + offset)
        distances = [self.config.range_m]
        for position, direction in ((self.x, dx), (self.y, dy)):
            if abs(direction) > 1e-12:
                wall = self.config.arena_m if direction > 0 else 0.0
                distances.append((wall - position) / direction)
        for circle in self.obstacles:
            ox, oy = self.x - circle.x, self.y - circle.y
            projection = ox * dx + oy * dy
            discriminant = projection**2 - (ox**2 + oy**2 - circle.radius**2)
            if discriminant >= 0:
                distance = -projection - math.sqrt(discriminant)
                if distance >= 0:
                    distances.append(distance)
        return max(0.0, min(distances))

    def step(self, action: Action, *, emergency_stop: bool = False) -> Step:
        if self.done:
            raise RuntimeError("Call reset before step, including after episode end")
        cfg = self.config
        invalid = not all(math.isfinite(a) for a in action)
        if invalid or emergency_stop:
            self.done = True
            return Step(
                self.observe(),
                action,
                (0.0, 0.0),
                "rejected",
                False,
                0.0,
                0.0,
                True,
                False,
                "invalid_action" if invalid else "emergency_stop",
            )
        left, right = (max(-1.0, min(1.0, a)) for a in action)
        executed = (left, right)
        safety = "accepted" if executed == action else "clipped"
        left *= cfg.wheel_speed_m_s
        right *= cfg.wheel_speed_m_s
        velocity, omega = (left + right) / 2, (right - left) / cfg.wheel_base_m
        power = cfg.idle_w + cfg.drive_w_per_m_s * (abs(left) + abs(right))
        duration = min(cfg.dt_s, self.energy / power)
        count = max(1, math.ceil(duration / 0.02))
        interval = duration / count
        half_angle = omega * interval / 2
        sinc = math.sin(half_angle) / half_angle if half_angle else 1.0
        travel = velocity * interval * sinc
        # The arc lies within this distance of its chord (bounded second derivative).
        margin = abs(velocity * omega) * interval**2 / 8
        radius = cfg.radius_m + margin
        x, y, theta = self.x, self.y, self.theta
        collision = False
        for _ in range(count):
            nx = x + travel * math.cos(theta + half_angle)
            ny = y + travel * math.sin(theta + half_angle)
            if (
                min(nx, ny, x, y) <= radius
                or max(nx, ny, x, y) >= cfg.arena_m - radius
                or any(
                    segment_distance(x, y, nx, ny, o.x, o.y) <= o.radius + radius
                    for o in self.obstacles
                )
            ):
                collision = True
                break
            x, y, theta = nx, ny, theta + omega * interval
        if not collision:
            self.x, self.y, self.theta = x, y, math.remainder(theta, math.tau)
        used = min(self.energy, power * duration)
        self.energy = max(0.0, self.energy - used)
        self.time_s += duration
        self.steps += 1
        terminated = self.energy <= 1e-12
        truncated = self.steps >= cfg.max_steps and not terminated
        self.done = terminated or truncated
        reason = "energy_exhausted" if terminated else "time_limit" if truncated else "running"
        return Step(
            self.observe(),
            action,
            executed,
            safety,
            collision,
            0.0 if collision else abs(velocity) * duration,
            used,
            terminated,
            truncated,
            reason,
        )
