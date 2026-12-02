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


def test_queued_orders_cannot_extend_integrated_lease() -> None:
    route = Route()
    env = GroundEnv(Config(dt_s=0.05, max_steps=30))
    env.reset(seed=1)
    s = route.supervisor
    assert env.step(route.tick(1, (0.5, 0.5))).distance_m > 0
    route.live = False
    duplicate = s.step(50, command=Command(1, 1, 0, 50, (-1, -1)))
    assert duplicate == (0.5, 0.5)
    assert env.step(duplicate).distance_m > 0  # Old output remains leased; no new payload.
    assert s.step(100) == (0.5, 0.5)
    pose = (env.x, env.y, env.theta)
    assert env.step(route.tick(101, (1, 1))).executed == ZERO
    assert (env.x, env.y, env.theta) == pose and s.watchdog.latched
    assert s.step(102, operator_token=1, operator_session=1, heartbeat=(1, 1, 102)) == ZERO
    stale = s.step(114, command=Command(1, 2, 1, 103, (1, 1)))
    assert env.step(stale).executed == ZERO
    assert s.step(201) == ZERO and not s.watchdog.latched
    assert s.step(202) == ZERO and s.watchdog.latched  # Stale did not renew rearm lease.
    assert (env.x, env.y, env.theta) == pose

    from d4x.operator_rearm import Supervisor

    restarted = Supervisor(2)
    assert restarted.step(0, operator_token=0, operator_session=2, heartbeat=(2, 0, 0)) == ZERO
    old = restarted.step(1, command=Command(1, 1, 99, 1, (1, 1)))
    assert env.step(old).executed == ZERO and (env.x, env.y, env.theta) == pose
    assert restarted.step(99) == ZERO and not restarted.watchdog.latched
    assert restarted.step(100) == ZERO and restarted.watchdog.latched
    assert restarted.step(101, operator_token=1, operator_session=2, heartbeat=(2, 1, 101)) == ZERO
    fresh = restarted.step(102, command=Command(2, 2, 0, 102, (0.5, 0.5)))
    assert env.step(fresh).distance_m > 0
