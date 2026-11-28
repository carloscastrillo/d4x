import numpy as np
import pytest

from d4x.noise_discrimination import draws, risk
from d4x.noise_sensitivity import bounded_certificate


def test_known_gain_and_bound() -> None:
    old, new = np.full(3, 1.12), np.ones(3)
    outcomes = tuple([(0.94, 0.94, 0.94), (1.06, 1.06, 1.06)] * 256)
    result = bounded_certificate(old, new, outcomes)
    assert risk(old, np.full(3, 0.94), np.full(3, 1.06)) - risk(
        new, np.full(3, 0.94), np.full(3, 1.06)
    ) == pytest.approx(0.0036)
    assert result["empirical_gain"] == pytest.approx(0.0036)
    assert result["range_width"] == pytest.approx(0.0072)
    assert result["radius"] == pytest.approx(0.000582, abs=1e-6)
    assert result["lower_bound"] == pytest.approx(0.003018, abs=1e-6)


def test_clipping_and_small_mismatch() -> None:
    clean = np.array([0.01, 1.0, 1.99])
    train = draws(28800, "train", clean, 128)
    test = draws(28800, "test", clean, 512)
    assert not np.array_equal(train, test[:128])
    assert np.allclose(sorted(set(train[:, 0])), [0, 0.07])
    assert np.allclose(sorted(set(train[:, 2])), [1.93, 2])
    same = bounded_certificate(clean, clean, tuple(map(tuple, test)))
    assert same["range_width"] == 0
    assert same["progress_signal"] == 0
