import numpy as np
import pytest

from d4x.dynamics import RidgeModel
from d4x.rollout import recursive


def test_recursive_prediction_accumulates_without_teacher_forcing() -> None:
    weights = np.zeros((21, 3))
    weights[0] = [0.1, -0.2, 0.3]
    model = RidgeModel(np.zeros(20), np.ones(20), weights, True)
    initial = np.array([[0.5, 0.5, 0.5]])
    predicted = recursive(model, initial, np.zeros((1, 3, 2)))
    assert predicted == pytest.approx(
        np.array([[[0.6, 0.3, 0.8], [0.7, 0.1, 1.0], [0.8, 0.0, 1.0]]])
    )
    assert initial == pytest.approx(np.array([[0.5, 0.5, 0.5]]))
    with pytest.raises(ValueError, match="bounded"):
        recursive(model, initial, np.full((1, 3, 2), np.nan))
