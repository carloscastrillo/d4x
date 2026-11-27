import io
import json
from pathlib import Path

from d4x.practice_noise import observed_competence
from d4x.reaching import load_protocol, train


def test_feedback_is_seeded_bounded_and_clean_is_unchanged() -> None:
    assert observed_competence(0.5, 11, 1, True) == observed_competence(0.5, 11, 1, True)
    assert observed_competence(0.5, 11, 1, True) != observed_competence(0.5, 11, 2, True)
    assert observed_competence(0.5, 11, 1, False) == 0.5
    assert 0 <= observed_competence(0, 11, 1, True) <= 0.1
    assert 0.9 <= observed_competence(1, 11, 1, True) <= 1


def test_uniform_practice_is_invariant_to_feedback_noise() -> None:
    protocol, goals = load_protocol(
        Path("experiments/reaching.toml"), Path("experiments/session-06-goals/goals.json")
    )
    protocol.update(attempts=48, window=2, train_scenes=[27000, 27001])
    clean, noisy = io.StringIO(), io.StringIO()
    first, summary = train(
        protocol,
        goals,
        11,
        "uniform",
        clean,
        lambda score, index: observed_competence(score, 11, index, False),
    )
    second, other = train(
        protocol,
        goals,
        11,
        "uniform",
        noisy,
        lambda score, index: observed_competence(score, 11, index, True),
    )
    assert sum(summary["attempts_by_goal"]) == 48
    assert first.export() == second.export()
    assert summary == other
    clean_rows = [json.loads(line) for line in clean.getvalue().splitlines()]
    noisy_rows = [json.loads(line) for line in noisy.getvalue().splitlines()]
    for a, b in zip(clean_rows, noisy_rows, strict=True):
        a.pop("observed_competence")
        b.pop("observed_competence")
        assert a == b


def test_clean_feedback_preserves_legacy_practice() -> None:
    protocol, goals = load_protocol(
        Path("experiments/reaching.toml"), Path("experiments/session-06-goals/goals.json")
    )
    protocol.update(attempts=12, train_scenes=[27000, 27001])
    legacy, clean = io.StringIO(), io.StringIO()
    old_model, old_summary = train(protocol, goals, 11, "progress", legacy)
    new_model, new_summary = train(
        protocol, goals, 11, "progress", clean, lambda score, index: score
    )
    assert old_model.export() == new_model.export()
    new_summary.pop("positive_priority_slots")
    assert old_summary == new_summary
    old_rows = [json.loads(line) for line in legacy.getvalue().splitlines()]
    new_rows = [json.loads(line) for line in clean.getvalue().splitlines()]
    for old, new in zip(old_rows, new_rows, strict=True):
        assert new.pop("observed_competence") == old["competence"]
        assert old == new
