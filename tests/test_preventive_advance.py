"""Development tests for the fixed preventive limit."""

from d4x.preventive_advance import guard
from d4x.sim import Observation
from d4x.supervised_reaching import attempt


def test_guard_boundary_and_wheel_limits() -> None:
    near = Observation(0, (0.18, 1, 1), 1)
    far = Observation(0, (0.180001, 1, 1), 1)
    assert guard(far, (1, 0.5)) == (1, 0.5)
    assert guard(near, (1, 0.5)) == (0.25, -0.25)
    assert guard(near, (-0.5, -1)) == (-0.5, -1)
    assert guard(near, (1, -1)) == (1, -1)
    for left in (-1.0, -0.5, 0.0, 0.5, 1.0):
        for right in (-1.0, -0.5, 0.0, 0.5, 1.0):
            result = guard(near, (left, right))
            assert all(-1 <= v <= 1 for v in result)
            assert abs((result[1] - result[0]) - (right - left)) < 1e-12


def test_guarded_route_and_default_unchanged() -> None:
    goal = [0.0, 0.0, 0.0]
    original = attempt(3, goal, lambda obs: (0.5, 0.5))
    explicit = attempt(3, goal, lambda obs: (0.5, 0.5), guard=None)
    guarded = attempt(3, goal, lambda obs: (0.5, 0.5), guard=guard)
    assert original == explicit and "interventions" not in original
    assert guarded["interventions"] > 0
    assert not guarded["unexpected_stop"] and not guarded["zero_failed"]


def test_observation_loss_guard_through_route() -> None:
    import math

    from d4x.preventive_advance import guard_observation
    from d4x.sim import Config, GroundEnv
    from d4x.supervised_reaching import Route

    env = GroundEnv(Config(dt_s=0.05, max_steps=40))
    sample = env.reset(seed=1)
    route = Route()
    forward = (0.5, 0.5)
    assert env.step(route.tick(1, guard_observation(sample, forward, 0.0))).distance_m > 0
    invalid = [
        None,
        Observation(0, (1, 1, math.nan), 1),
        Observation(0, (1, 1, math.inf), 1),
        Observation(0, (1, 1, -1), 1),
        Observation(0, (1, 1), 1),  # type: ignore[arg-type]
        Observation(math.nan, (1, 1, 1), 1),
        Observation(1, (1, 1, 1), 1),
        Observation(0, (1, 1, 1), 1),
    ]
    for index, obs in enumerate(invalid):
        pose = (env.x, env.y, env.theta)
        now = 0.101 if index == len(invalid) - 1 else 0.0
        applied = route.tick(2 + index, guard_observation(obs, forward, now))
        result = env.step(applied)
        assert sum(result.executed) <= 0 and result.distance_m == 0
        assert (env.x, env.y, env.theta) == pose
        assert guard_observation(obs, (0, 0), now) == (0, 0)
    assert guard_observation(sample, forward, 0.1) == guard(sample, forward)
    assert guard_observation(sample, forward, math.nextafter(0.1, math.inf)) == (0, 0)
    shifted = Observation(1.0, (1, 1, 1), 1)
    assert guard_observation(shifted, forward, 1.0 + 0.1) == forward
    assert guard_observation(shifted, forward, math.nextafter(1.0 + 0.1, math.inf)) == (0, 0)
    assert guard_observation(Observation(0, (1, None, 1), 1), forward, 0) == (0, 0)  # type: ignore[arg-type]
    assert guard_observation(sample, forward, math.inf) == (0, 0)
    assert guard_observation(sample, forward, "bad") == (0, 0)
    assert guard_observation(None, (-0.5, -0.5), 0) == (-0.5, -0.5)
    assert guard_observation(None, (1, -1), 0) == (1, -1)


def test_recovered_observation_cannot_rearm_lost_emitter() -> None:
    from d4x.operator_rearm import ZERO, Command
    from d4x.preventive_advance import guard_observation
    from d4x.sim import Config, GroundEnv
    from d4x.supervised_reaching import Route

    env = GroundEnv(Config(dt_s=0.05, max_steps=20))
    sample = env.reset(seed=1)
    route = Route()
    forward = (0.5, 0.5)
    assert env.step(route.tick(1, guard_observation(sample, forward, 0))).distance_m > 0
    route.live = False
    assert route.tick(100, guard_observation(None, forward, 0.099)) == forward
    pose = (env.x, env.y, env.theta)
    recovered = env.observe()
    assert (
        env.step(route.tick(101, guard_observation(recovered, forward, recovered.time_s))).executed
        == ZERO
    )
    assert route.supervisor.watchdog.latched and (env.x, env.y, env.theta) == pose
    assert route.tick(102, guard_observation(recovered, forward, recovered.time_s)) == ZERO
    supervisor = route.supervisor
    assert supervisor.step(103, operator_token=1, operator_session=1, heartbeat=(1, 1, 103)) == ZERO
    assert not supervisor.watchdog.latched
    assert env.step(supervisor.step(104)).executed == ZERO
    assert (env.x, env.y, env.theta) == pose
    fresh = Command(
        1, supervisor.generation, 1, 105, guard_observation(recovered, forward, recovered.time_s)
    )
    assert env.step(supervisor.step(105, command=fresh)).distance_m > 0
