"""Contracts for the frozen selection and provenance rules."""

import numpy as np

from d4x.experience_diversity import diversity, pool_from_attempts


def test_diversity_uses_realized_effect_distance_and_index_ties() -> None:
    means = np.array(
        [
            [0, 0, 0],
            [10, 0, 0],
            [-10, 0, 0],
            [0, 5, 0],
            [0, -5, 0],
            [1, 0, 0],
            [-1, 0, 0],
            [0, 0, 1],
        ]
    )
    selected = diversity(means)
    assert selected[:3] == [1, 2, 3]
    assert len(set(selected)) == 7


def test_pool_excludes_warmup_and_bounds_distinct_commands() -> None:
    rows = [
        {
            "attempt": i,
            "scene": 63200 + i % 10,
            "goal": 0,
            "parameters": [i, i],
            "trace": [{"executed": [i, i]}],
        }
        for i in range(400)
    ]
    pool = pool_from_attempts(rows)
    assert len(pool) == 21
    assert all(r["attempt"] >= 320 and r["draw"] >= 0.2 for r in pool)
    assert len({tuple(r["parameters"]) for r in pool}) == 21
