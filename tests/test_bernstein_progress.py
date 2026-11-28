import math

import numpy as np
import pytest

from d4x.bernstein_progress import bernstein, observe


def test_bound_and_identity() -> None:
    old, new = (1.12,) * 3, (1.0,) * 3
    targets = ((0.8,) * 3, (1.2,) * 3, (1.0,) * 3)
    result = bernstein(old, new, targets, 2, 0.05 / 80)
    values = np.array(
        [
            np.mean(
                (np.array(old) / 2 - np.array(y) / 2) ** 2
                - (np.array(new) / 2 - np.array(y) / 2) ** 2
            )
            for y in targets
        ]
    )
    width = 0.12
    radius = math.sqrt(2 * values.var(ddof=1) * math.log(3200) / 3) + 7 * width * math.log(3200) / 6
    assert result["sample_variance"] == pytest.approx(values.var(ddof=1))
    assert result["lower_bound"] == pytest.approx(values.mean() - radius)
    identity = bernstein(new, new, targets, 2, 0.05 / 80)
    assert identity["lower_bound"] == 0
    assert identity["progress_signal"] == 0
    with pytest.raises(ValueError):
        bernstein(old, new, targets[:1], 2, 0.05 / 80)
    with pytest.raises(ValueError):
        bernstein(old, new, ((3.0, 0.0, 0.0),) * 2, 2, 0.05 / 80)


def test_streams_are_separate() -> None:
    clean = np.array([0.0, 1.0, 2.0])
    assert not np.array_equal(observe(29600, "old", clean, 128), observe(29600, "test", clean, 128))
