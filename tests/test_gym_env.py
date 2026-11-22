import numpy as np
import pytest
from gymnasium.utils.env_checker import check_env

from d4x.gym_env import GroundGymEnv
from d4x.sim import Config, GroundEnv


def test_official_gymnasium_checker() -> None:
    check_env(GroundGymEnv(), skip_render_check=True)


def test_adapter_matches_core_and_keeps_hidden_truth_out_of_observation() -> None:
    config = Config(max_steps=4)
    adapter, core = GroundGymEnv(config), GroundEnv(config)
    observation, info = adapter.reset(seed=42)
    core.reset(seed=42)
    assert info == {"scene_seed": 42}
    assert observation.shape == (5,) and observation.dtype == np.float64
    for action in ((0.5, 0.8), (2.0, -2.0), (0.0, 0.0), (-1.0, -1.0)):
        observation, reward, terminated, truncated, info = adapter.step(np.array(action))
        expected = core.step(action)
        assert adapter.observation_space.contains(observation)
        assert observation[1:4] == pytest.approx(np.array(expected.observation.ranges_m) / 2.0)
        assert observation[-1] == pytest.approx(expected.observation.energy_fraction)
        assert reward == 0.0
        assert (terminated, truncated) == (expected.terminated, expected.truncated)
        assert info["executed_action"] == pytest.approx(expected.executed)
        assert info["energy_used_j"] == pytest.approx(expected.energy_used_j)
        assert (adapter.core.x, adapter.core.y) == pytest.approx((core.x, core.y))
        assert set(info) == {"reason", "safety", "executed_action", "collision", "energy_used_j"}
    with pytest.raises(RuntimeError, match="reset"):
        adapter.step(np.zeros(2))


def test_energy_termination_is_not_time_truncation() -> None:
    env = GroundGymEnv(Config(energy_j=0.01))
    env.reset(seed=1)
    observation, _, terminated, truncated, info = env.step(np.ones(2))
    assert terminated and not truncated and info["reason"] == "energy_exhausted"
    assert observation[-1] == 0


def test_malformed_shape_does_not_move_and_nonfinite_command_stops() -> None:
    env = GroundGymEnv()
    initial, _ = env.reset(seed=5)
    with pytest.raises(ValueError, match="shape"):
        env.step(np.zeros(3))
    assert env.core.time_s == 0
    observation, _, terminated, _, info = env.step(np.array([np.inf, 0.0]))
    assert terminated and info["reason"] == "invalid_action"
    assert observation == pytest.approx(initial)
    assert info["executed_action"] == pytest.approx((0, 0))


def test_reset_without_seed_continues_a_reproducible_scene_sequence() -> None:
    first, second = GroundGymEnv(), GroundGymEnv()
    first.reset(seed=22)
    second.reset(seed=22)
    initial, _ = first.reset()
    repeated, _ = second.reset()
    assert initial == pytest.approx(repeated)
    another, info = first.reset()
    assert info["scene_seed"] != 22
    assert not np.array_equal(another, initial)
