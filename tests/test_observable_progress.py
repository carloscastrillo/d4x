import numpy as np
import pytest

from d4x.observable_progress import observe
from d4x.progress import certify


def test_streams_clipping_and_certificate_known_answer() -> None:
    clean = np.array([0.0, 1.0, 2.0])
    old = observe(29500, "old", clean, 128)
    train = observe(29500, "train", clean, 128)
    assert np.array_equal(old, observe(29500, "old", clean, 128))
    assert not np.array_equal(old, train)
    assert np.all((old >= 0) & (old <= 2))
    assert np.any(old[:, 0] == 0) and np.any(old[:, 2] == 2)
    result = certify((1.12,) * 3, (1.0,) * 3, ((1.0,) * 3,) * 65536, 2, 0.05 / 60)
    assert result["empirical_gain"] == pytest.approx(0.0036)
    assert result["range_width"] == pytest.approx(0.12)
    assert result["lower_bound"] == pytest.approx(
        0.0036 - 0.12 * np.sqrt(np.log(1200) / (2 * 65536))
    )
    assert certify((1.0,) * 3, (1.0,) * 3, ((1.0,) * 3,), 2, 0.05 / 60)["progress_signal"] == 0
