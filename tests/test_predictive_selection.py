from collections import deque

from d4x.predictive_selection import fit, losses, samples, selection
from d4x.reaching import attempt
from d4x.sim import Action, Config, GroundEnv, Observation


def test_fixed_horizon_keeps_default_stopping() -> None:
    env = GroundEnv(Config(max_steps=20))
    goal = [v / env.config.range_m for v in env.reset(seed=61300).ranges_m]

    def policy(_: Observation) -> Action:
        return (0.0, 0.0)

    assert attempt(env, 61300, goal, policy, 0.1, 0.01)["steps"] == 0
    result = attempt(env, 61300, goal, policy, 0.1, 0.01, fixed_horizon=True)
    assert result["steps"] == 20
    assert len(samples(result)) == 60


def test_fit_support_and_paired_loss() -> None:
    cell = (0, 0, 1, 1)
    rows = [(cell, 0.1, 0.2)] * 20
    model = fit(rows)
    assert cell not in fit(rows[:19])
    assert losses(rows, model)[1] < losses(rows, model)[0]
    assert losses(rows, {})[0] == losses(rows, {})[1]


def test_coupled_warmup_and_zero_fallback() -> None:
    histories: list[deque[float]] = [deque(maxlen=8) for _ in range(8)]
    for index in range(64):
        goal, _ = selection(61000, histories, "predictive", index)
        assert goal == selection(61000, histories, "uniform", index)[0]
        histories[goal].append(0.0)
    assert all(len(h) == 8 for h in histories)
    for index in range(64, 100):
        goal, row = selection(61000, histories, "predictive", index)
        assert goal == selection(61000, histories, "uniform", index)[0]
        assert not row["weighted"]
