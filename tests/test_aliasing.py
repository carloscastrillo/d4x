"""Check finite-population bounds independently and verify actual aliased steps."""

import hashlib
from pathlib import Path

import pytest

from d4x.aliasing import (
    best_central_coverage,
    make_case,
    population,
    radius95,
    read_protocol,
    risk,
    run,
)
from d4x.observations import Frame
from d4x.sim import Config


def test_known_number_risk_and_coverage_oracle() -> None:
    first, second = (1.0, 1.0, 1.0), (1.0, 1.5, 1.0)
    outcomes = population(first, second, 0.1)
    assert risk((1.0, 1.25, 1.0), outcomes) == pytest.approx(1 / 48 + 0.01 / 3)
    assert risk(first, outcomes) == pytest.approx(0.045)
    assert radius95(outcomes) == pytest.approx(0.35)
    assert best_central_coverage(outcomes, 0.2) == 0.5
    assert best_central_coverage(outcomes, 0.4) == 1.0
    clean = population(first, second, 0.0)
    assert radius95(clean) == 0.25
    assert best_central_coverage(clean, 0.0) == 0.5


def test_actual_simulator_pair_has_identical_input_and_different_target() -> None:
    protocol = read_protocol(Path("experiments/aliasing.toml"))
    pair, metrics = make_case(Config(max_steps=1), protocol, 0)
    far, near = pair["worlds"]
    assert Frame.from_dict(far["current"]) == Frame.from_dict(near["current"])
    assert far["executed"] == near["executed"] == (-0.45, 0.45)
    assert far["current"]["channels"][0]["values"] == [2.0, 2.0, 2.0]
    assert far["following"]["channels"][0]["values"][1] == pytest.approx(1.5)
    assert near["following"]["channels"][0]["values"][1] == pytest.approx(0.95)
    assert metrics["gate_passed"] and metrics["central_target_gap_m"] == pytest.approx(0.55)
    assert all(world["safety"] == "accepted" and not world["collision"] for world in pair["worlds"])


def test_identical_world_negative_control_leaves_only_added_noise() -> None:
    protocol = read_protocol(Path("experiments/aliasing.toml"))
    protocol["near_distances_m"] = protocol["far_distances_m"][:]
    protocol["near_radius_m"] = protocol["far_radius_m"]
    _, metrics = make_case(Config(max_steps=1), protocol, 0)
    assert not metrics["gate_passed"] and metrics["central_target_gap_m"] == 0
    for row in metrics["levels"]:
        assert row["aliasing_mse_floor_m2"] == 0
        assert row["conditional_mean_oracle_mse_m2"] == pytest.approx(
            row["known_noise_mse_floor_m2"]
        )
        assert row["best_coverage_at_probe_radius"] == 1.0


@pytest.mark.parametrize(
    "replacement",
    [
        "commands = [true, 0.55, 0.65, 0.75, 0.85]",
        "noise_amplitudes_m = [nan]",
        "noise_amplitudes_m = [1e308]",
        "near_radius_m = -1",
        "commands = [0.5, 0.5, 0.65, 0.75, 0.85]",
    ],
)
def test_bad_protocol_rejected_before_data(tmp_path: Path, replacement: str) -> None:
    original = Path("experiments/aliasing.toml").read_text(encoding="utf-8")
    key = replacement.split(" = ")[0]
    text = "\n".join(
        replacement if line.startswith(key + " = ") else line for line in original.splitlines()
    )
    path = tmp_path / "invalid.toml"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(ValueError):
        read_protocol(path)


def test_complete_frozen_counterexamples_replay(tmp_path: Path) -> None:
    first, replay = tmp_path / "first", tmp_path / "replay"
    report = run(Path("experiments/aliasing.toml"), first)
    assert report == run(Path("experiments/aliasing.toml"), replay)
    assert report["gate_passed"] and len(report["cases"]) == 5
    for case in report["cases"]:
        assert case["identical_current_packets_and_features"]
        assert case["central_target_gap_m"] == pytest.approx(0.55)
        clean, noisy = case["levels"]
        assert clean["minimum_radius95_m"] == pytest.approx(0.275)
        assert noisy["minimum_radius95_m"] == pytest.approx(0.305)
        for row in case["levels"]:
            assert row["aliasing_mse_floor_m2"] == pytest.approx(0.55**2 / 12)
            assert row["decomposition_error"] < 1e-12
            assert row["best_coverage_at_probe_radius"] == 0.5
    assert (
        {p.name for p in first.iterdir()}
        == {p.name for p in replay.iterdir()}
        == {"pairs.json", "report.json", "manifest.json"}
    )
    for path in first.iterdir():
        with path.open("rb") as a, (replay / path.name).open("rb") as b:
            assert (
                hashlib.file_digest(a, "sha256").digest()
                == hashlib.file_digest(b, "sha256").digest()
            )
    with pytest.raises(FileExistsError):
        run(Path("experiments/aliasing.toml"), first)
