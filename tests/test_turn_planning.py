import hashlib
import json
import math
from pathlib import Path

import pytest

from d4x import turn_planning
from d4x.sim import GroundEnv, Step
from d4x.turn_planning import Plan, choose, run


def test_chooses_a_hand_calculated_turn_and_breaks_equal_terminal_ties() -> None:
    plan, predicted = choose((0, 1, 2), goal_m=1.27, yaw_per_command=0.48)
    assert plan == (0, 0, 0.45)
    assert predicted == pytest.approx((1, 1, 1 + 0.216 / (math.pi / 4)))
    zero, _ = choose((1, 1, 1), goal_m=0.65, yaw_per_command=0.48)
    assert zero == (0, 0, 0)


@pytest.mark.parametrize(
    "profile,goal,yaw",
    [
        ((1, 2), 1, 0.48),
        ((0, True, 2), 1, 0.48),
        ((0, 1, math.nan), 1, 0.48),
        ((0, 1, 2), 2.01, 0.48),
        ((0, 1, 2), 1, 0.6),
    ],
)
def test_rejects_malformed_observations_and_out_of_view_plans(
    profile: tuple[float, ...], goal: float, yaw: float
) -> None:
    with pytest.raises(ValueError, match="within the stripe"):
        choose(profile, goal, yaw)


def test_offline_frozen_choices_precede_all_oracle_steps_and_replay_exactly(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    oracle_started = False
    original_step = GroundEnv.step

    def observed_step(
        env: GroundEnv, action: tuple[float, float], *, emergency_stop: bool = False
    ) -> Step:
        nonlocal oracle_started
        oracle_started = True
        return original_step(env, action, emergency_stop=emergency_stop)

    def observed_choice(
        profile: tuple[float, ...], goal: float, yaw: float
    ) -> tuple[Plan, tuple[float, ...]]:
        assert not oracle_started
        return choose(profile, goal, yaw)

    monkeypatch.setattr(GroundEnv, "step", observed_step)
    monkeypatch.setattr(turn_planning, "choose", observed_choice)
    first, replay = tmp_path / "first", tmp_path / "replay"
    report = run(first)
    oracle_started = False
    run(replay)
    manifest = json.loads((first / "manifest.json").read_bytes())
    for path in first.iterdir():
        assert path.read_bytes() == (replay / path.name).read_bytes()
        if path.name != "manifest.json":
            assert (
                hashlib.sha256(path.read_bytes()).hexdigest()
                == manifest["artifacts_sha256"][path.name]
            )
    scenes = json.loads((first / "scenes.json").read_bytes())
    assert report["scene_count"] == 20 and report["query_count"] == 60
    assert [scene["seed"] for scene in scenes] == list(range(25000, 25020))
    assert all(len(scene["audit_candidates"]) == 27 for scene in scenes)
    choices = [choice for scene in scenes for choice in scene["choices"]]
    for mode, value in report["mean_absolute_goal_error_m"].items():
        expected = (
            math.fsum(
                abs(row["outcomes"][mode]["observed_m"][-1] - row["goal_m"]) for row in choices
            )
            / 60
        )
        assert value == pytest.approx(expected)
    wins = sum(
        math.fsum(row["outcomes"]["compact9"]["error_m"] for row in scene["choices"])
        < math.fsum(row["outcomes"]["legacy3"]["error_m"] for row in scene["choices"])
        for scene in scenes
    )
    assert wins == report["scene_wins_compact9_vs_legacy3"]
    mae = report["mean_absolute_goal_error_m"]
    assert report["gate_passed"] == (
        mae["compact9"] < mae["legacy3"]
        and mae["legacy3"] - mae["compact9"] >= 0.2 * mae["legacy3"]
        and wins >= 12
    )
    with pytest.raises(FileExistsError):
        run(first)
