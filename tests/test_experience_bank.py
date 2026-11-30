"""Focused contracts for ADR 0042."""

from typing import Any

import numpy as np

from d4x import experience_bank as study
from d4x.reaching import motor_draws


def test_bank_requires_prior_memory_and_excludes_warmup_and_duplicates() -> None:
    rows: list[dict[str, Any]] = []
    for index in range(400):
        pair = [index / 1000, index / 1000]
        rows.append(
            {
                "attempt": index,
                "scene": 62000 + index % 10,
                "goal": 0,
                "parameters": pair,
                "trace": [{"executed": pair}],
            }
        )
    bank = study.bank_from_attempts(rows)
    expected = [i for i in range(320, 400) if motor_draws(61, i)[0] >= 0.2][:7]
    assert [entry["attempt"] for entry in bank] == expected
    assert len({tuple(entry["parameters"]) for entry in bank}) == 7


def test_choices_keep_effects_attached_to_options() -> None:
    rows = [
        {
            "seed": seed,
            "option": option,
            "initial": [i / 20, 0, 0],
            "effect": [option * 10 + i, 0, 0],
        }
        for i, seed in enumerate(study.TRAIN)
        for option in range(7)
    ]
    selected = study.choices(
        np.array([[1.0, 0.0, 0.0]]), np.array([0.0, 0.0, 0.0]), rows, [2, 0, 3, 1, *range(4, 20)]
    )
    by_condition = {item["condition"]: item for item in selected}
    assert by_condition["contextual"]["prediction"] == [1.0, 0.0, 0.0]
    assert by_condition["shuffled_context"]["prediction"][0] == 4 / 3
