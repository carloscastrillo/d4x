"""Development checks for supervised reaching; no nominal scenes."""

from d4x.operator_rearm import ZERO, Command
from d4x.policies import RandomPolicy, heuristic
from d4x.reaching import InverseMemory
from d4x.sim import Config, GroundEnv
from d4x.supervised_reaching import Route, attempt


def test_arrival_and_hold() -> None:
    env = GroundEnv(Config(dt_s=0.05, max_steps=44))
    env.reset(seed=1)
    for _ in range(16):
        obs = env.step((0.7, 0.7)).observation
    goal = [v / env.config.range_m for v in obs.ranges_m]
    result = attempt(1, goal, lambda observation: (0.7, 0.7))
    assert result["success"] and result["distance_m"] > 0
    assert result["hold_ticks"] == 4 and result["hold_distance_m"] == 0
    assert not result["zero_failed"] and not result["departed"]


def test_loss_and_trusted_rearm() -> None:
    route = Route()
    env = GroundEnv(Config(dt_s=0.05, max_steps=20))
    env.reset(seed=1)
    motion = env.step(route.tick(1, (0.5, 0.5)))
    assert motion.distance_m > 0
    route.live = False
    assert route.tick(100, (0.5, 0.5)) == (0.5, 0.5)
    before_stop = (env.x, env.y, env.theta)
    stopped = env.step(route.tick(101, (0.5, 0.5)))
    assert stopped.executed == ZERO and stopped.distance_m == 0
    assert (env.x, env.y, env.theta) == before_stop
    assert route.supervisor.watchdog.latched and route.sequence == 1
    assert route.tick(151, (0.5, 0.5)) == ZERO
    s = route.supervisor
    assert s.step(152, operator_token=1, operator_session=1, heartbeat=(1, 1, 100)) == ZERO
    assert s.step(153, heartbeat=(1, 2, 153)) == ZERO
    assert s.watchdog.latched
    assert s.step(154, operator_token=1, operator_session=1, heartbeat=(1, 2, 154)) == ZERO
    assert not s.watchdog.latched
    stopped = env.step(s.step(155))
    assert stopped.executed == ZERO and stopped.distance_m == 0
    assert (env.x, env.y, env.theta) == before_stop
    recovered = env.step(s.step(156, command=Command(1, s.generation, 1, 156, (0.5, 0.5))))
    assert recovered.distance_m > 0


def test_all_arms_use_route() -> None:
    env = GroundEnv(Config(dt_s=0.05, max_steps=44))
    obs = env.reset(seed=2)
    initial = [v / env.config.range_m for v in obs.ranges_m]
    goal = [0.2, 0.3, 0.4]
    memory = InverseMemory(1)
    memory.record(initial, goal, (0.4, 0.4))
    memory.freeze()
    for policy in (
        lambda o: (0.4, 0.4),
        RandomPolicy(1),
        heuristic,
        lambda o: memory.query(initial, goal),
        lambda o: memory.query(initial, goal),
    ):
        result = attempt(2, goal, policy)
        assert result["ticks"] > 0 and not result["unexpected_stop"]
