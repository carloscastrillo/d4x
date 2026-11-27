import numpy as np

from d4x.noise_discrimination import draws
from d4x.progress import certify
from d4x.sim import Config, GroundEnv


def test_measurements_are_separate_bounded_and_reproducible() -> None:
    clean = np.array([0.01, 1.0, 1.99])
    train = draws(28700, "train", clean, 128)
    test = draws(28700, "test", clean, 128)
    assert np.array_equal(train, draws(28700, "train", clean, 128))
    assert not np.array_equal(train, test)
    assert np.allclose(sorted(set(train[:, 0])), [0, 0.07])
    assert np.allclose(sorted(set(train[:, 2])), [1.93, 2])


def test_fixed_scene_and_known_gain() -> None:
    a, b = GroundEnv(Config(max_steps=1)), GroundEnv(Config(max_steps=1))
    assert a.reset(seed=28700) == b.reset(seed=28700)
    assert a.step((0.7, 0.7)) == b.step((0.7, 0.7))
    result = certify((1, 1, 1), (0, 0, 0), ((0, 0, 0),), 2, 0.05)
    assert result["empirical_gain"] == 0.25
