"""Development checks for guarded burst learning."""

from pathlib import Path

from d4x.guarded_burst_learning import proposal, summarize, train
from d4x.reaching import load_protocol


def test_two_policy_tick_prefix() -> None:
    base = (0.9, -0.5)
    for tick in range(4):
        assert proposal(base, (2.0, -1.0), 0.1, tick) == (1.0, -0.6)
    assert proposal(base, (2.0, -1.0), 0.1, 4) == base
    assert proposal(base, (2.0, -1.0), 0.0, 0) == base


def test_paired_training_budget_and_freeze() -> None:
    protocol, goals = load_protocol(
        Path("experiments/reaching.toml"), Path("experiments/session-06-goals/goals.json")
    )
    protocol["attempts"] = 8
    control, a = train(protocol, goals, 11, False)
    burst, b = train(protocol, goals, 11, True)
    assert [(r["scene"], r["goal"], r["noise"]) for r in a] == [
        (r["scene"], r["goal"], r["noise"]) for r in b
    ]
    assert all(r["ticks"] == 40 and r["updates"] == 1 for r in a + b)
    assert all(r["changed_proposals"] == 0 for r in a)
    assert all(r["changed_proposals"] <= 4 for r in b)
    assert control.frozen and burst.frozen and control.count == burst.count == 8


def test_summary_exclusions_and_violations() -> None:
    row = {
        "initially_achieved": False,
        "success": True,
        "contacts": 0,
        "zero_failed": False,
        "unexpected_stop": False,
        "hold_distance_m": 0,
        "departed": False,
    }
    result = summarize([row, {**row, "initially_achieved": True, "contacts": 2, "success": False}])
    assert result["eligible"] == 1 and result["success"] == 1 and result["contact_episodes"] == 1
