"""Tests for frozen movement planning."""

import json
from dataclasses import replace
from pathlib import Path

import pytest

from d4x import movement_planning as planning
from d4x.multi_length_planning import SETS as MULTI_LENGTH_SETS
from d4x.sim import Action, GroundEnv, Step


def test_prediction_uses_nominal_motion_and_validates_input() -> None:
    profile = (1.0,) * 9
    assert planning.predict(profile, (planning.ADVANCE,) * 3) == pytest.approx(
        (0.973, 0.946, 0.919)
    )
    with pytest.raises(ValueError):
        planning.predict((1.0,) * 8, (planning.ADVANCE,) * 3)
    with pytest.raises(ValueError):
        planning.predict(profile, ((2.0, 2.0),) * 3)


def test_replay_causality_and_independent_summary(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    stepped = False
    original_step = GroundEnv.step
    original_choose = planning.choose

    def checked_step(env: GroundEnv, action: Action, *, emergency_stop: bool = False) -> Step:
        nonlocal stepped
        stepped = True
        return original_step(env, action, emergency_stop=emergency_stop)

    def checked_choose(
        profile: tuple[float, ...], goal: float, candidates: tuple[tuple[Action, ...], ...]
    ) -> tuple[tuple[Action, ...], tuple[float, ...]]:
        assert not stepped
        return original_choose(profile, goal, candidates)

    monkeypatch.setattr(GroundEnv, "step", checked_step)
    monkeypatch.setattr(planning, "choose", checked_choose)
    first, second = tmp_path / "first", tmp_path / "second"
    report = planning.run(first)
    stepped = False
    planning.run(second)
    assert all(p.read_bytes() == (second / p.name).read_bytes() for p in first.iterdir())
    scenes = json.loads((first / "scenes.json").read_bytes())
    assert [s["seed"] for s in scenes] == list(range(26000, 26020))
    for scene in scenes:
        assert len(scene["audit_candidates"]) == 64
        for choice in scene["choices"]:
            for name, plans in planning.SETS.items():
                candidates = [
                    c
                    for c in scene["audit_candidates"]
                    if tuple(map(tuple, c["plan"])) in plans and c["safe"]
                ]
                best = min(abs(c["steps"][-1]["observed_m"] - choice["goal_m"]) for c in candidates)
                assert choice["outcomes"][name]["oracle_error_m"] == pytest.approx(best)
    for name in planning.SETS:
        outcomes = [c["outcomes"][name] for s in scenes for c in s["choices"]]
        assert report["modes"][name]["success_count"] == sum(
            o["safe"] and o["error_m"] <= 0.1 for o in outcomes
        )
        assert report["modes"][name]["ceiling_count"] == sum(
            o["oracle_error_m"] <= 0.1 for o in outcomes
        )
    assert report["modes"]["advance"]["ceiling_count"] >= report["modes"]["turn"]["ceiling_count"]


def test_incidents_are_failures_and_excluded_from_oracle(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    original_step = GroundEnv.step

    def collision_on_advance(
        env: GroundEnv, action: Action, *, emergency_stop: bool = False
    ) -> Step:
        step = original_step(env, action, emergency_stop=emergency_stop)
        return replace(step, collision=True) if action == planning.ADVANCE else step

    monkeypatch.setattr(GroundEnv, "step", collision_on_advance)
    report = planning.run(tmp_path / "incidents")
    scenes = json.loads((tmp_path / "incidents" / "scenes.json").read_bytes())
    assert report["modes"]["advance"]["incident_count"] > 0
    for scene in scenes:
        for choice in scene["choices"]:
            outcome = choice["outcomes"]["advance"]
            if not outcome["safe"]:
                assert not outcome["success"] and outcome["regret_m"] is None
            assert outcome["oracle_error_m"] == choice["outcomes"]["turn"]["oracle_error_m"]


def test_long_advance_prediction_and_repertoire() -> None:
    profile = (1.0,) * 9
    plan = (planning.ADVANCE, planning.LONG_ADVANCE, planning.ADVANCE)
    assert planning.predict(profile, plan) == pytest.approx((0.973, 0.919, 0.892))
    assert len(MULTI_LENGTH_SETS["turn"]) == 64
    assert len(MULTI_LENGTH_SETS["advance"]) == 125
    assert set(MULTI_LENGTH_SETS["turn"]) < set(MULTI_LENGTH_SETS["advance"])
