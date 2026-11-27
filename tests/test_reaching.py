import hashlib
import io
import json
import math
from pathlib import Path

import numpy as np
import pytest

from d4x.reaching import (
    InverseMemory,
    attempt,
    competence,
    evaluate,
    load_protocol,
    motor_draws,
    run,
)
from d4x.sim import Config, GroundEnv


def test_inverse_conditions_on_initial_and_target_ranges_and_keeps_earliest_tie() -> None:
    memory = InverseMemory(4)
    memory.record([0, 0, 0], [1, 1, 1], [-0.5, 0.5])
    memory.record([1, 1, 1], [1, 1, 1], [0.25, 0.75])
    memory.record([0, 0, 0], [1, 1, 1], [1, -1])
    memory.record([0, 0, 0], [0, 0, 0], [0.8, -0.8])
    assert memory.query([0.01, 0, 0], [0.99, 1, 1]) == (-0.5, 0.5)
    assert memory.query([0.99, 1, 1], [0.99, 1, 1]) == (0.25, 0.75)
    assert memory.query([0, 0, 0], [0, 0, 0]) == (0.8, -0.8)
    with pytest.raises(ValueError, match="capacity"):
        memory.record([0, 0, 0], [0, 0, 0], [0, 0])
    memory.freeze()
    with pytest.raises(RuntimeError, match="frozen"):
        memory.record([0, 0, 0], [0, 0, 0], [0, 0])
    with pytest.raises(ValueError):
        memory.parameters[0] = [0, 0]


@pytest.mark.parametrize(
    "initial,achieved,parameters",
    [
        ([math.nan, 0, 0], [0, 0, 0], [0, 0]),
        ([0, 0, 0], [0, math.inf, 0], [0, 0]),
        ([0, 0, 0], [0, 1.1, 0], [0, 0]),
        ([0, 0, 0], [0, 0, 0], [-1.1, 0]),
        ([0, 0, 0], [0, 0, 0], [True, 0]),
        ([0, 0], [0, 0, 0], [0, 0]),
    ],
)
def test_invalid_examples_cannot_enter_memory(
    initial: list[float], achieved: list[float], parameters: list[float]
) -> None:
    memory = InverseMemory(1)
    with pytest.raises(ValueError):
        memory.record(initial, achieved, parameters)
    assert memory.count == 0
    with pytest.raises(ValueError, match="No executed"):
        memory.query([0, 0, 0], [0, 0, 0])


def test_competence_is_bounded_improvement_and_motor_draws_are_independent() -> None:
    assert competence(0.8, 0.2, 1e-9) == pytest.approx(0.75)
    assert competence(0.2, 0.8, 1e-9) == 0
    assert competence(0.2, 0, 1e-9) == 1
    assert competence(0, 1e-9, 1e-9) == 0
    with pytest.raises(ValueError):
        competence(1, math.nan, 1e-9)
    with pytest.raises(ValueError):
        competence(0, 0, 0)
    draws = motor_draws(11, 0)
    np.random.default_rng(123).normal(size=100)
    assert motor_draws(11, 0) == draws
    assert motor_draws(11, 1) != draws


def test_success_at_reset_and_after_first_step_share_the_same_stopping_rule() -> None:
    env = GroundEnv(Config(max_steps=20))
    observation = env.reset(seed=13000)
    initial = [v / env.config.range_m for v in observation.ranges_m]
    unchanged = attempt(env, 13000, initial, lambda obs: (1, 1), 0.1, 1e-9)
    assert unchanged["initially_achieved"] and unchanged["success"]
    assert unchanged["steps"] == unchanged["competence"] == 0
    env.reset(seed=13000)
    observation = env.step((-1, 1)).observation
    desired = [v / env.config.range_m for v in observation.ranges_m]
    reached = attempt(env, 13000, desired, lambda obs: (-1, 1), 1e-8, 1e-9)
    assert not reached["initially_achieved"]
    assert reached["success"] and reached["steps"] == 1
    assert reached["trace"][0]["executed"] == (-1, 1)
    assert reached["competence"] == 1


def test_evaluation_requires_frozen_memory_and_never_updates_it() -> None:
    protocol, goals = load_protocol(
        Path("experiments/reaching.toml"), Path("experiments/session-06-goals/goals.json")
    )
    memory = InverseMemory(1)
    memory.record([0, 0, 0], [1, 1, 1], [0.5, -0.5])
    with pytest.raises(ValueError, match="Freeze"):
        evaluate(protocol, goals, 11, "progress", memory, io.StringIO())
    memory.freeze()
    before = memory.export()
    log = io.StringIO()
    report = evaluate(protocol, goals, 11, "progress", memory, log)
    assert memory.export() == before
    rows = [json.loads(line) for line in log.getvalue().splitlines()]
    assert len(rows) == 160
    nontrivial = [r for r in rows if not r["initially_achieved"]]
    assert report["nontrivial_pairs"] == len(nontrivial)
    assert report["success_fraction"] == sum(r["success"] for r in nontrivial) / len(nontrivial)
    assert all(row["steps"] <= 20 for row in rows)
    assert all(step["executed"] == [0.5, -0.5] for row in rows for step in row["trace"])


def test_full_preregistered_experiment_replays_offline_and_hashes_all_evidence(
    tmp_path: Path,
) -> None:
    goals = Path("experiments/session-06-goals/goals.json")
    protocol = Path("experiments/reaching.toml")
    first, replay = tmp_path / "first", tmp_path / "replay"
    report = run(goals, protocol, first)
    run(goals, protocol, replay)
    assert {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in first.iterdir()} == {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in replay.iterdir()
    }
    manifest = json.loads((first / "manifest.json").read_text())
    for name, digest in manifest["artifacts_sha256"].items():
        assert hashlib.sha256((first / name).read_bytes()).hexdigest() == digest
    assert report["sensory_goals_only"] and not report["physical_safety_validated"]
    for strategy in ("progress", "uniform"):
        for seed in (11, 22, 33, 44, 55):
            model = json.loads((first / f"model-{strategy}-{seed}.json").read_text())
            training = report["training"][strategy][str(seed)]
            assert model["frozen"]
            assert model["examples"] + training["initially_achieved"] == 800
            assert sum(training["attempts_by_goal"]) == 800
            assert model["capacity"] == 800
    train_scenes, evaluation_scenes = manifest["scenes"].values()
    assert set(train_scenes.values()).isdisjoint(evaluation_scenes.values())
    assert sum(1 for _ in (first / "attempts.jsonl").open()) == 8000
    assert sum(1 for _ in (first / "evaluation.jsonl").open()) == 4000
    with pytest.raises(FileExistsError):
        run(goals, protocol, first)


def test_bad_input_hash_and_scene_overlap_fail_before_writing(tmp_path: Path) -> None:
    source = Path("experiments/reaching.toml").read_text()
    bad_protocol = tmp_path / "bad.toml"
    goals = Path("experiments/session-06-goals/goals.json")
    bad_protocol.write_text(source.replace("15000,", "13000,"))
    with pytest.raises(ValueError, match="disjoint"):
        run(goals, bad_protocol, tmp_path / "overlap")
    bad_protocol.write_text(source.replace("ac69bca234a69a3a", "0000000000000000"))
    with pytest.raises(ValueError, match="checksum"):
        run(goals, bad_protocol, tmp_path / "hash")
    assert not (tmp_path / "overlap").exists() and not (tmp_path / "hash").exists()
