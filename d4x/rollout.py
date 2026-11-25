"""Measure recursive predictions conditional on recorded executed actions."""

import argparse
import hashlib
import statistics
import tomllib
from pathlib import Path
from typing import Any

import numpy as np

from d4x.dataset import strict_json, verify
from d4x.dynamics import Array, RidgeModel
from d4x.experiment import write_json


def recursive(model: RidgeModel, initial: Array, actions: Array) -> Array:
    if (
        initial.ndim != 2
        or initial.shape[1] != 3
        or actions.ndim != 3
        or actions.shape[0] != len(initial)
        or actions.shape[2] != 2
        or actions.shape[1] < 1
        or not np.all(np.isfinite(initial))
        or not np.all(np.isfinite(actions))
        or np.any((initial < 0) | (initial > 1))
        or np.any(np.abs(actions) > 1)
    ):
        raise ValueError("Expected bounded ranges (N,3) and executed actions (N,H,2)")
    state = initial.copy()
    predictions = []
    for action in actions.transpose(1, 0, 2):
        state = np.clip(state + model.delta(state, action), 0.0, 1.0)
        predictions.append(state)
    return np.stack(predictions, axis=1)


def run(dataset: Path, protocol_path: Path, output: Path) -> dict[str, Any]:
    protocol = tomllib.loads(protocol_path.read_text(encoding="utf-8"))
    horizons = protocol["horizons"]
    if (
        not isinstance(horizons, list)
        or not horizons
        or any(type(h) is not int or h < 1 for h in horizons)
        or len(set(horizons)) != len(horizons)
    ):
        raise ValueError("Horizons must be distinct positive integers")
    selection_path = Path("experiments/session-03/selection.json")
    prior_path = Path("experiments/session-05/report.json")
    for path, key in ((selection_path, "selection_sha256"), (prior_path, "prior_report_sha256")):
        if hashlib.sha256(path.read_bytes()).hexdigest() != protocol[key]:
            raise ValueError("Frozen model/prior report identity mismatch")
    manifest = verify(dataset)
    start, count = protocol["evaluation_seed_start"], protocol["evaluation_scene_count"]
    if type(start) is not int or type(count) is not int or count < 5:
        raise ValueError("Invalid evaluation scene range")
    if manifest["splits"]["test"] != list(range(start, start + count)):
        raise ValueError("Evaluation seeds do not match frozen protocol")
    old = strict_json(Path("experiments/session-02/dataset-manifest.json").read_text())
    for split in ("train", "validation"):
        # These partitions are not used for fitting or prediction in this diagnostic.
        if (
            manifest["splits"][split] != old["splits"][split]
            or manifest["scenes"][split] != old["scenes"][split]
        ):
            raise ValueError("Original training/selection scenes changed")
    for name in (
        "session-02/dataset-manifest.json",
        "session-04/fresh-data-manifest.json",
        "session-05/fresh-data-manifest.json",
    ):
        previous = strict_json((Path("experiments") / name).read_text())
        seeds = {s for group in previous["splits"].values() for s in group}
        scenes = {s for group in previous["scenes"].values() for s in group.values()}
        if seeds.intersection(manifest["splits"]["test"]) or scenes.intersection(
            manifest["scenes"]["test"].values()
        ):
            raise ValueError("Evaluation overlaps previously used scenes")
    config = tomllib.loads((dataset / "dataset.toml").read_text())
    reference = tomllib.loads(Path("experiments/dataset.toml").read_text())
    if config["environment"] != reference["environment"]:
        raise ValueError("Environment changed")
    values = strict_json(selection_path.read_text())["ridge"]["model"]
    model = RidgeModel(
        np.array(values["mean"]),
        np.array(values["scale"]),
        np.array(values["weights"]),
        values["with_actions"],
    )
    episodes: dict[str, list[Any]] = {}
    with (dataset / "test.jsonl").open(encoding="utf-8") as handle:
        for line in handle:
            row = strict_json(line)
            episodes.setdefault(row["episode_id"], []).append(row)
    errors: dict[tuple[int, str], list[tuple[str, str, Array, Array]]] = {
        (h, name): [] for h in horizons for name in ("persistence", "ridge")
    }
    windows = 0
    for episode, rows in episodes.items():
        n = len(rows) - max(horizons) + 1
        if n < 1:
            raise ValueError("Episode too short for matched horizon windows")
        initial = (
            np.array([r["observation"]["ranges_m"] for r in rows[:n]])
            / config["environment"]["range_m"]
        )
        actions = np.array([r["action_executed"] for r in rows], dtype=np.float64)
        future_actions = np.stack([actions[i : i + n] for i in range(max(horizons))], axis=1)
        predictions = recursive(model, initial, future_actions)
        windows += n
        for h in horizons:
            target = (
                np.array([r["next_observation"]["ranges_m"] for r in rows[h - 1 : h - 1 + n]])
                / config["environment"]["range_m"]
            )
            for name, predicted in (("persistence", initial), ("ridge", predictions[:, h - 1])):
                absolute = np.abs(predicted - target)
                errors[h, name].append(
                    (
                        rows[0]["scene_id"],
                        episode.split(":")[0],
                        np.mean(absolute**2, axis=1),
                        absolute,
                    )
                )
    report: dict[str, Any] = {
        "conditional_on_recorded_actions": True,
        "windows_per_horizon_and_predictor": windows,
        "horizons": {},
    }
    for h in horizons:
        report["horizons"][str(h)] = {}
        for name in ("persistence", "ridge"):
            groups = errors[h, name]
            scene_mse = {
                scene: float(np.mean(np.concatenate([e for s, _, e, _ in groups if s == scene])))
                for scene in sorted({s for s, _, _, _ in groups})
            }
            report["horizons"][str(h)][name] = {
                "scene_mse": scene_mse,
                "mean_scene_mse": statistics.mean(scene_mse.values()),
                "absolute_error_p95": float(
                    np.quantile(np.concatenate([a.ravel() for _, _, _, a in groups]), 0.95)
                ),
                "policy_mse": {
                    p: statistics.mean(
                        float(np.mean(e)) for _, policy, e, _ in groups if policy == p
                    )
                    for p in ("random", "heuristic")
                },
            }
    final = report["horizons"][str(max(horizons))]
    prior_gate = strict_json(prior_path.read_text())["models"]["ridge"]["utility_gate_passed"]
    report["prior_interval_gate_passed"] = prior_gate
    report["planning_research_gate_passed"] = bool(
        prior_gate
        and final["ridge"]["mean_scene_mse"] < final["persistence"]["mean_scene_mse"]
        and final["ridge"]["absolute_error_p95"] <= protocol["max_p95_absolute_error"]
    )
    output.mkdir(parents=True, exist_ok=False)
    write_json(output / "report.json", report)
    write_json(
        output / "manifest.json",
        {
            "protocol": protocol,
            "protocol_sha256": hashlib.sha256(protocol_path.read_bytes()).hexdigest(),
            "dataset_manifest_sha256": hashlib.sha256(
                (dataset / "dataset-manifest.json").read_bytes()
            ).hexdigest(),
            "source_sha256": {
                n: hashlib.sha256((Path(__file__).parent / n).read_bytes()).hexdigest()
                for n in ("rollout.py", "dynamics.py", "dataset.py", "experiment.py", "sim.py")
            },
            "report_sha256": hashlib.sha256((output / "report.json").read_bytes()).hexdigest(),
        },
    )
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--protocol", type=Path, default=Path("experiments/rollout.toml"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(run(args.dataset, args.protocol, args.output))


if __name__ == "__main__":
    main()
