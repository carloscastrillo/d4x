"""Contracts for the frozen context-conditioned effect study."""

import numpy as np
import pytest

from d4x import contextual_effects as study
from d4x.reachability_audit import RICH


def training_fixture() -> list[dict[str, object]]:
    return [
        {
            "seed": seed,
            "option": option,
            "initial": [index / 20, 0.0, 0.0],
            "effect": [option * 10.0 + index, 0.0, 0.0],
        }
        for index, seed in enumerate(study.TRAIN_SEEDS)
        for option in range(len(RICH))
    ]


def test_group_shuffle_moves_context_only_and_preserves_effect_identity() -> None:
    rows = training_fixture()
    permutation = [2, 0, 3, 1, *range(4, len(study.TRAIN_SEEDS))]
    target = np.asarray([[1.0, 0.0, 0.0]])
    choices = study.choose(target, np.asarray([0.0, 0.0, 0.0]), rows, permutation)
    by_condition = {row["condition"]: row for row in choices}

    # Contextual option 0 averages effects 0, 1, 2; the grouped shuffle maps
    # nearest contexts 0, 1, 2 to original effect rows 1, 3, 0 instead.
    assert by_condition["contextual"]["option"] == 0
    assert by_condition["contextual"]["predicted_error"] == 0.0
    assert by_condition["shuffled_context"]["option"] == 0
    assert by_condition["shuffled_context"]["predicted_error"] == pytest.approx(1.0 / 3.0)
    assert all(0 <= row["option"] < len(RICH) for row in choices)


def test_choices_use_only_train_and_current_reset() -> None:
    rows = training_fixture()
    permutation = np.random.default_rng(6101).permutation(20).tolist()
    targets = np.asarray([[1.0, 0.0, 0.0], [11.0, 0.0, 0.0]])
    initial = np.asarray([0.0, 0.0, 0.0])
    choices = study.choose(targets, initial, rows, permutation)
    altered_unused_values = [dict(row, forbidden_evaluation_result=999) for row in rows]
    assert choices == study.choose(targets, initial, altered_unused_values, permutation)
    assert len(choices) == 2 * len(study.CONDITIONS)
    assert all(
        set(row) == {"target_index", "condition", "option", "predicted_error"} for row in choices
    )


def test_shuffle_control_clearing_gate_rejects_contextual_claim() -> None:
    selected = []
    for seed in study.TEST_SEEDS:
        for target_index in range(study.TARGET_COUNT):
            for condition in study.CONDITIONS:
                choice = {
                    "seed": seed,
                    "target_index": target_index,
                    "condition": condition,
                    "option": 0,
                }
                error = 1.0 if condition == "blind" else 0.8
                selected.append(
                    {
                        "seed": seed,
                        "target": [0.0, 0.0, 0.0],
                        "choice": choice,
                        "outcome": {
                            "effect": [error, 0.0, 0.0],
                            "incident": False,
                            "steps": study.HORIZON,
                            "energy_used_j": 0.0,
                        },
                    }
                )
    report = study.summarize(selected, [])
    assert report["contextual_vs_blind_scene_wins_losses_ties"] == [20, 0, 0]
    assert report["shuffled_context_clears_same_error_criteria"]
    assert not report["gate_passed"]


def test_geometry_transfer_uses_fixed_arenas_and_seeds(
    monkeypatch: pytest.MonkeyPatch, tmp_path: object
) -> None:
    from pathlib import Path

    seen: list[tuple[int, float]] = []
    original = study.snapshot

    def capture(seed: int, option: int, arena_m: float = 6.0) -> dict[str, object]:
        seen.append((seed, arena_m))
        return original(seed, option, arena_m)

    monkeypatch.setattr(study, "snapshot", capture)
    study.run(Path(str(tmp_path)) / "geometry", True)
    assert {seed for seed, arena in seen if arena == 6.0} == set(range(60000, 60020))
    assert {seed for seed, arena in seen if arena == 8.0} == set(range(60100, 60140))
