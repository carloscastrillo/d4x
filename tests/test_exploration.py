import filecmp
import hashlib
import io
import json
import math
from pathlib import Path
from typing import Any

import pytest

from d4x.discovery import execute
from d4x.exploration import choose_intensity, perturb, read_protocol, run, trial
from d4x.reaching import InverseMemory


def test_selection_corrects_for_four_candidates_and_can_abstain() -> None:
    scores = {
        sigma: {str(scene): scene * scale for scene in range(40)}
        for sigma, scale in ((0.01, 0.0008), (0.05, 0.002), (0.1, 0.00265), (0.2, 0.004))
    }
    selected = choose_intensity(scores, 0.1, 0.1)
    assert selected["sigma"] == 0.05  # Without correction, sigma0.1 would incorrectly qualify.
    assert selected["radius"] == pytest.approx(0.078)
    assert selected["candidate_miscoverage"] == pytest.approx(0.025)
    assert selected["active"]
    fallback = choose_intensity({s: {str(i): 1.0 for i in range(40)} for s in scores}, 0.1, 0.1)
    assert fallback["sigma"] == fallback["radius"] == 0 and not fallback["active"]
    with pytest.raises(ValueError, match="Too few"):
        choose_intensity({s: dict(list(v.items())[:38]) for s, v in scores.items()}, 0.1, 0.1)


@pytest.mark.parametrize("bad", ["scenes", "nonfinite", "range", "alpha"])
def test_invalid_calibration_cannot_choose_noise(bad: str) -> None:
    scores = {0.01: {str(i): 0.1 for i in range(40)}, 0.2: {str(i): 0.5 for i in range(40)}}
    alpha = 0.1
    if bad == "scenes":
        scores[0.2].pop("0")
    elif bad == "nonfinite":
        scores[0.01]["0"] = math.nan
    elif bad == "range":
        scores[0.01]["0"] = 1.01
    else:
        alpha = 0
    with pytest.raises(ValueError):
        choose_intensity(scores, alpha, 0.1)


def test_gaussian_draws_clip_to_motor_domain_and_reject_nonfinite_input() -> None:
    assert perturb((0.9, -0.9), (3, -3), 0.2) == (1, -1)
    assert perturb((0.9, -0.9), (3, -3), 0) == (0.9, -0.9)
    for noise, sigma in (((math.nan, 0), 0.1), ((0, 0), math.inf), ((0, 0), -0.1)):
        with pytest.raises(ValueError):
            perturb((0, 0), noise, sigma)


def test_common_draws_frozen_memory_and_duplicate_controls_really_execute(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    memory = InverseMemory(1)
    memory.record([0.2, 0.3, 0.4], [0.5, 0.6, 0.7], [0.25, -0.5])
    goals = [[0.5, 0.6, 0.7]]
    with pytest.raises(ValueError, match="frozen"):
        trial(memory, goals, "progress", 11, 18000, {"fixed": 0.2}, io.StringIO())
    memory.freeze()
    before = memory.export()
    executions = []

    def tracked(parameters: tuple[float, float], duration: int, scene: int) -> dict[str, Any]:
        executions.append((parameters, duration, scene))
        return execute(parameters, duration, scene)

    monkeypatch.setattr("d4x.exploration.execute", tracked)
    first = trial(
        memory, goals, "progress", 11, 18000, {"fixed": 0.2, "calibrated": 0.2}, io.StringIO()
    )
    assert len(executions) == 3  # Real baseline and two real duplicate-command executions.
    replay = trial(
        memory, goals, "progress", 11, 18000, {"calibrated": 0.2, "fixed": 0.2}, io.StringIO()
    )
    assert first == replay
    assert first["fixed"]["parameters"] == first["calibrated"]["parameters"]
    assert first["zero"]["response"] == 0
    assert first["fixed"]["noise"] == first["zero"]["noise"]
    assert first["fixed"]["steps"] == first["calibrated"]["steps"] == 20
    assert memory.export() == before
    with pytest.raises(ValueError, match="reserved"):
        trial(memory, goals, "progress", 11, 18000, {"zero": 0.2}, io.StringIO())


def test_protocol_rejects_changed_practice_overlap_and_insufficient_calibration(
    tmp_path: Path,
) -> None:
    source = Path("experiments/exploration.toml").read_text()
    path = tmp_path / "protocol.toml"
    args = (Path("experiments/reaching.toml"), Path("experiments/session-06-goals/goals.json"))
    path.write_text(source.replace("481f53d46f75abc5", "0000000000000000"))
    with pytest.raises(ValueError, match="checksum"):
        run(path, *args, tmp_path / "bad")
    assert not (tmp_path / "bad").exists()
    for forbidden in (18000, 13000, 15000, 100):
        path.write_text(source.replace("19000,", f"{forbidden},"))
        with pytest.raises(ValueError, match="disjoint"):
            read_protocol(path, *args)
    path.write_text(source.replace("18038, 18039", ""))
    with pytest.raises(ValueError, match="Too few"):
        read_protocol(path, *args)


def test_full_calibrated_experiment_replays_offline_and_freezes_before_test(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def forbidden(*args: Any, **kwargs: Any) -> Any:
        raise AssertionError("Previous evaluations cannot enter exploration calibration")

    monkeypatch.setattr("d4x.reaching.evaluate", forbidden)
    monkeypatch.setattr("d4x.discovery.run", forbidden)
    original_trial = trial

    def checked_trial(*args: Any, **kwargs: Any) -> dict[str, dict[str, Any]]:
        scene, handle = args[4], args[6]
        if scene >= 19000:
            directory = Path(handle.name).parent
            calibrated = json.loads((directory / "calibration.json").read_text())
            assert sum(len(seeds) for seeds in calibrated.values()) == 10
            assert len(list(directory.glob("model-*.json"))) == 10
        return original_trial(*args, **kwargs)

    monkeypatch.setattr("d4x.exploration.trial", checked_trial)
    args = (
        Path("experiments/exploration.toml"),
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
    assert report["calibrated"] == json.loads((first / "calibration.json").read_text())
    assert sum(1 for _ in (first / "training.jsonl").open()) == 8000
    assert sum(1 for _ in (first / "calibration-executions.jsonl").open()) == 2000
    assert sum(1 for _ in (first / "evaluation.jsonl").open()) == 600
    for source, seeds in report["results"].items():
        for seed, policies in seeds.items():
            assert policies["zero"]["tolerance_coverage"] == 1
            assert policies["zero"]["mean_response"] == 0
            assert all(policy["steps"] == 400 for policy in policies.values())
            model = json.loads((first / f"model-{source}-{seed}.json").read_text())
            assert model["frozen"] and model["examples"] == 800
    assert not report["physical_safety_validated"] and not report["learning_benefit_validated"]
    with pytest.raises(FileExistsError):
        run(*args, first)
