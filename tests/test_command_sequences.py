"""Checks for the preregistered sequence comparison."""

import numpy as np

from d4x.command_sequences import choose, gate, snapshot
from d4x.experience_diversity import pool_from_attempts


def test_two_segments_and_supervisor() -> None:
    first, second = (0.2, 0.3), (-0.4, 0.1)
    row = snapshot(64900, 0, (first, second))
    assert row["steps"] == 6
    assert [s["proposed"] for s in row["trace"]] == [first] * 3 + [second] * 3
    assert all(s["safety"] == "accepted" for s in row["trace"])
    unsafe = snapshot(64900, 0, ((2.0, 0.0), second))
    assert unsafe["incident"] and unsafe["trace"][0]["safety"] == "clipped"


def test_gate_boundaries() -> None:
    assert gate(1, 0.9, 16, (0, 0))
    assert not gate(1, 0.9001, 16, (0, 0))
    assert not gate(1, 0.9, 15, (0, 0))
    assert not gate(1, 0.9, 16, (0, 1))
    assert not gate(0, 0, 20, (0, 0))


def test_selector_uses_nearest_training_only() -> None:
    rows = [
        {"option": i, "seed": s, "initial": [float(s), 0, 0], "effect": [float(i), 0, 0]}
        for i in range(7)
        for s in range(4)
    ]
    selected = choose(np.array([[2.0, 0, 0]]), np.zeros(3), rows)
    assert selected[0]["option"] == 2
    rows[-1]["effect"] = [-999, 0, 0]
    assert choose(np.array([[2.0, 0, 0]]), np.zeros(3), rows) == selected


def test_pool_rejects_unexecuted_commands() -> None:
    rows = [
        {"attempt": 0, "trace": [{"executed": [0, 0]}]},
        {"attempt": 320, "parameters": [1, 1], "trace": [{"executed": [0, 0]}]},
    ]
    assert pool_from_attempts(rows) == []
