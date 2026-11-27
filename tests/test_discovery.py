import copy
import filecmp
import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from d4x.discovery import Option, candidates, evaluate_options, execute, read_protocol, run
from d4x.sim import Config, GroundEnv


def example() -> dict[str, Any]:
    return {
        "strategy": "progress",
        "seed": 11,
        "scene": 13000,
        "attempt": 0,
        "steps": 2,
        "initial_ranges": [0.2, 0.4, 0.8],
        "final_ranges": [0.3, 0.1, 0.9],
        "goal": 7,
        "competence": 0.6,
        "trace": [
            {"executed": [0.25, -0.5], "ranges": [0.25, 0.3, 0.8]},
            {"executed": [0.25, -0.5], "ranges": [0.3, 0.1, 0.9]},
        ],
    }


def test_candidate_descriptor_preserves_duration_and_ignores_goal_labels() -> None:
    row = example()
    selected = candidates([row], "progress", 11, [13000], 20)
    assert len(selected) == 1
    option = selected[0]
    assert option.parameters == (0.25, -0.5) and option.duration == 2
    np.testing.assert_allclose(option.effect, [0.1, -0.3, 0.1], atol=1e-15)
    row["goal"], row["competence"] = "arbitrary label", -999
    assert candidates([row], "progress", 11, [13000], 20) == selected
    row["steps"], row["trace"] = 0, []
    assert candidates([row], "progress", 11, [13000], 20) == []


@pytest.mark.parametrize("fault", ["scene", "duration", "trace", "commands", "final", "nonfinite"])
def test_bad_attempts_cannot_become_options(fault: str) -> None:
    row = copy.deepcopy(example())
    if fault == "scene":
        row["scene"] = 17000
    elif fault == "duration":
        row["steps"] = True
    elif fault == "trace":
        row["trace"].pop()
    elif fault == "commands":
        row["trace"][1]["executed"] = [0.5, -0.5]
    elif fault == "final":
        row["final_ranges"] = [0.5, 0.5, 0.5]
    else:
        row["initial_ranges"][0] = float("nan")
    with pytest.raises(ValueError):
        candidates([row], "progress", 11, [13000], 20)


def test_option_executes_its_actual_duration_and_supervisor_controls() -> None:
    env = GroundEnv(Config(max_steps=20))
    initial = np.asarray(env.reset(seed=13000).ranges_m) / 2
    env.step((-1, 1))
    step = env.step((-1, 1))
    expected = np.asarray(step.observation.ranges_m) / 2 - initial
    result = execute((-1, 1), 2, 13000)
    assert result["steps"] == 2
    np.testing.assert_array_equal(result["effect"], expected)
    assert all(row["executed"] == (-1, 1) for row in result["trace"])
    assert result["energy_used_j"] == pytest.approx(0.4)
    assert execute((-1, 1), 20, 13000)["effect"] != result["effect"]
    with pytest.raises(ValueError):
        execute((1.1, 0), 2, 13000)
    with pytest.raises(ValueError):
        execute((0, 0), 21, 13000)


def test_real_collapsed_options_have_one_effect_and_known_coverage() -> None:
    option = Option(0, 13000, (0.2, 0.4, 0.8), (0.2, 0.4, 0.8), (0, 0), 2)
    metrics, rows = evaluate_options(
        [option, option], 17000, np.asarray([[0, 0, 0], [0.2, 0, 0], [0.4, 0, 0]]), 0.15
    )
    assert metrics["unique_executed_effects"] == 1
    assert metrics["reference_coverage"] == pytest.approx(
        {"mean": 0.2, "p95": 0.38, "maximum": 0.4}
    )
    assert metrics["transfer_fraction"] == 1 and metrics["mean_effect_error"] == 0
    assert metrics["mean_pairwise_distance"] == 0
    assert metrics["steps"] == 4 and len(rows) == 2


def test_changed_inputs_and_spent_scenes_fail_before_output(tmp_path: Path) -> None:
    source = Path("experiments/discovery.toml").read_text()
    path = tmp_path / "protocol.toml"
    practice, goals = (
        Path("experiments/reaching.toml"),
        Path("experiments/session-06-goals/goals.json"),
    )
    path.write_text(source.replace("481f53d46f75abc5", "0000000000000000"))
    with pytest.raises(ValueError, match="checksum"):
        run(path, practice, goals, tmp_path / "bad")
    assert not (tmp_path / "bad").exists()
    for forbidden in (13000, 15000, 100):
        path.write_text(source.replace("17000,", f"{forbidden},"))
        with pytest.raises(ValueError, match="disjoint"):
            read_protocol(path, practice, goals)


def test_full_frozen_discovery_replays_offline_without_previous_evaluation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def forbidden(*args: Any, **kwargs: Any) -> Any:
        raise AssertionError("Previous evaluation cannot participate in discovery")

    monkeypatch.setattr("d4x.reaching.evaluate", forbidden)
    args = (
        Path("experiments/discovery.toml"),
        Path("experiments/reaching.toml"),
        Path("experiments/session-06-goals/goals.json"),
    )
    first, replay = tmp_path / "first", tmp_path / "replay"
    report = run(*args, first)
    run(*args, replay)
    assert {p.name for p in first.iterdir()} == {p.name for p in replay.iterdir()}
    for path in first.iterdir():
        assert filecmp.cmp(path, replay / path.name, shallow=False), path.name
    manifest = json.loads((first / "manifest.json").read_text())
    for name, digest in manifest["artifacts_sha256"].items():
        with (first / name).open("rb") as handle:
            assert hashlib.file_digest(handle, "sha256").hexdigest() == digest
    for name, digest in manifest["source_sha256"].items():
        assert hashlib.sha256((Path("d4x") / name).read_bytes()).hexdigest() == digest
    assert sum(1 for _ in (first / "training.jsonl").open()) == 8000
    assert sum(1 for _ in (first / "reference.jsonl").open()) == 640
    assert sum(1 for _ in (first / "evaluation.jsonl").open()) == 9600
    repertoires = json.loads((first / "repertoires.json").read_text())
    for source, seeds in report["results"].items():
        for seed, strategies in seeds.items():
            assert len(repertoires[source][seed]["farthest"]) == 16
            for scene in strategies["repeated"]["scenes"].values():
                assert scene["unique_executed_effects"] == 1
                assert scene["mean_pairwise_distance"] == 0
    assert report["same_scene_option_replay_passed"]
    assert not report["physical_safety_validated"]
    with pytest.raises(FileExistsError):
        run(*args, first)
