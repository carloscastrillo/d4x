import math
from collections.abc import Callable

import pytest

from d4x.sim import Circle, Config, GroundEnv


def empty_env(config: Config | None = None) -> GroundEnv:
    env = GroundEnv(config if config is not None else Config())
    env.reset(seed=0)
    env.obstacles = ()
    env.x, env.y, env.theta = 3.0, 3.0, 0.0
    return env


def test_straight_and_rotation_match_independent_kinematics() -> None:
    env = empty_env()
    initial = env.observe()
    step = env.step((1.0, 1.0))
    assert initial.time_s == 0 and initial.energy_fraction == 1.0
    assert (env.x, env.y, env.theta) == pytest.approx((3.06, 3.0, 0.0))
    assert step.distance_m == pytest.approx(0.06)
    assert step.energy_used_j == pytest.approx(0.2)
    env = empty_env()
    env.step((-1.0, 1.0))
    assert (env.x, env.y, env.theta) == pytest.approx((3.0, 3.0, 0.48))


def test_arc_matches_analytic_circle() -> None:
    env = empty_env(Config(dt_s=1.0))
    env.step((0.0, 0.5))
    assert (env.x, env.y, env.theta) == pytest.approx(
        (3 + 0.125 * math.sin(1.2), 3 + 0.125 * (1 - math.cos(1.2)), 1.2)
    )


def test_rays_measure_surface_distance_and_wall() -> None:
    env = empty_env()
    env.obstacles = (Circle(4.0, 3.0, 0.25),)
    assert env.observe().ranges_m[1] == pytest.approx(0.75)
    env.theta = math.pi
    env.x = 0.75
    assert env.observe().ranges_m[1] == pytest.approx(0.75)


@pytest.mark.parametrize("obstacle", [True, False])
def test_swept_disk_does_not_tunnel_or_cross_wall(obstacle: bool) -> None:
    env = empty_env(Config(dt_s=5.0))
    env.x = 1.0 if obstacle else 5.0
    env.obstacles = (Circle(2.0, 3.0, 0.01),) if obstacle else ()
    before = (env.x, env.y, env.theta)
    step = env.step((1.0, 1.0))
    assert step.collision
    assert (env.x, env.y, env.theta) == before
    assert step.distance_m == 0
    assert step.energy_used_j > 0  # commanded energy is spent even against contact


def test_supervisor_saturates_and_rejects_nonfinite_actions() -> None:
    env = empty_env()
    assert env.step((2.0, -3.0)).executed == (1.0, -1.0)
    before = (env.x, env.y, env.energy)
    step = env.step((math.nan, 0.0))
    assert step.executed == (0.0, 0.0)
    assert step.terminated and step.reason == "invalid_action"
    assert (env.x, env.y, env.energy) == before
    with pytest.raises(RuntimeError, match="reset"):
        env.step((1.0, 1.0))


def test_energy_budget_shortens_last_step_and_time_limit_is_distinct() -> None:
    env = empty_env(Config(energy_j=0.01))
    step = env.step((1.0, 1.0))
    assert step.terminated and not step.truncated
    assert env.energy == 0
    assert env.x == pytest.approx(3.003)
    assert env.time_s == pytest.approx(0.005)
    env = empty_env(Config(max_steps=1))
    step = env.step((0.0, 0.0))
    assert step.truncated and not step.terminated
    assert step.reason == "time_limit"


def test_emergency_stop_is_immediate_and_reset_restores_episode() -> None:
    env = empty_env()
    before = (env.x, env.y, env.energy)
    assert env.step((1.0, 1.0), emergency_stop=True).reason == "emergency_stop"
    assert (env.x, env.y, env.energy) == before
    env.reset(seed=10)
    assert not env.done and env.steps == 0 and env.energy == env.config.energy_j


@pytest.mark.parametrize(
    "factory",
    [
        lambda: Config(dt_s=0.0),
        lambda: Config(energy_j=math.inf),
        lambda: Config(wheel_base_m=-1.0),
        lambda: Config(max_steps=True),
    ],
)
def test_invalid_configuration_fails_before_motion(factory: Callable[[], Config]) -> None:
    with pytest.raises(ValueError):
        factory()


def test_step_requires_reset() -> None:
    with pytest.raises(RuntimeError, match="reset"):
        GroundEnv().step((0.0, 0.0))
