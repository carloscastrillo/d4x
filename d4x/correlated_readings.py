"""Matched extreme-correlation stress test of moving-scene replication."""

import argparse
import hashlib
import json
import platform
from pathlib import Path
from typing import Any

from d4x.episode_progress import fit
from d4x.moving_noise import trajectory
from d4x.moving_replication import screen
from d4x.state_conditioned_progress import fit_bins


def run(output: Path) -> None:
    output.mkdir(parents=True, exist_ok=False)
    train = [trajectory(i) for i in range(64600, 64625)]
    test = [trajectory(i) for i in range(64625, 64650)]
    episodes = [r["observations"] for r in train]
    pooled = fit(episodes)
    correction, counts = fit_bins(episodes, pooled)
    screens = [screen(r, correction) for r in test]
    clean = sum(s["clean_gain"] > 0 for s in screens)
    energy = sum(s["null_energy"] > 0 for s in screens)

    def metrics(threshold: float, key: str) -> dict[str, Any]:
        return {
            "positive": sum(s[key]["gain"] > threshold for s in screens),
            "false_alarm": sum(s[key]["null_gain"] > threshold for s in screens),
            "identity": sum(s[key]["identity_gain"] > threshold for s in screens),
            "mean_gain": sum(s[key]["gain"] for s in screens) / 25,
            "mean_null_gain": sum(s[key]["null_gain"] for s in screens) / 25,
        }

    sensitivity = {str(t): {k: metrics(t, k) for k in ("1", "16")} for t in (0, 0.0005, 0.001)}
    one, batch = sensitivity["0.0005"]["1"], sensitivity["0.0005"]["16"]

    def gate(m: dict[str, Any]) -> bool:
        return bool(
            m["positive"] >= 20
            and clean >= 20
            and m["false_alarm"] <= 5
            and m["identity"] == 0
            and energy >= 20
        )

    report = {
        "sensitivity": sensitivity,
        "correlated_1_and_16": one,
        "independent_single_gate": gate(one),
        "independent_batch_gate": gate(batch),
        "correlated_single_gate": gate(one),
        "correlated_batch_gate": gate(one),
        "independent_replication_gate": gate(batch)
        and batch["false_alarm"] < one["false_alarm"]
        and batch["positive"] >= one["positive"] - 1,
        "correlated_replication_gate": False,
        "clean_positive": clean,
        "nondegenerate_scenes": energy,
        "mean_clean_gain": sum(s["clean_gain"] for s in screens) / 25,
        "false_alarms_resolved": sum(
            s["1"]["null_gain"] > 0.0005 >= s["16"]["null_gain"] for s in screens
        ),
        "false_alarms_introduced": sum(
            s["16"]["null_gain"] > 0.0005 >= s["1"]["null_gain"] for s in screens
        ),
        "positives_lost": sum(s["1"]["gain"] > 0.0005 >= s["16"]["gain"] for s in screens),
        "positives_gained": sum(s["16"]["gain"] > 0.0005 >= s["1"]["gain"] for s in screens),
        "prediction_clips": sum(
            v["raw_q"] < 0 or v["raw_q"] > 1 for s in screens for v in s["values"]
        ),
        "zero_amplitude_readings": sum(
            x in (0, 2) for r in train + test for row in r["clean_m"] for x in row
        ),
        "null_zero_amplitude": sum(v["q"] in (0, 1) for s in screens for v in s["values"]),
        "incidents": {
            k: sum(bool(step[k]) for r in train + test for step in r["steps"])
            for k in ("collision", "terminated", "truncated")
        },
        "scored_samples_per_scene_per_control": {"single": 18, "batch": 288},
        "distinct_draws_per_scene_per_control": {
            "single": 18,
            "independent_batch": 288,
            "correlated_batch": 18,
        },
        "pairing": (
            "same trajectories, fit, forecasts and first reading; correlated batch repeats "
            "first reading per transition/channel/control"
        ),
    }
    data = {
        "train": train,
        "test": test,
        "pooled": pooled,
        "correction": correction,
        "counts": counts,
        "screens": screens,
    }

    def write(name: str, obj: Any) -> None:
        (output / name).write_text(
            json.dumps(obj, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n"
        )

    write("records.json", data)
    write("report.json", report)
    paths = [
        "d4x/correlated_readings.py",
        "d4x/moving_replication.py",
        "d4x/moving_noise.py",
        "d4x/episode_progress.py",
        "d4x/state_conditioned_progress.py",
        "d4x/sim.py",
        "docs/adr/0053-tra55-correlated-readings.md",
        "uv.lock",
        "pyproject.toml",
    ]
    write(
        "manifest.json",
        {
            "python": platform.python_version(),
            "preregistration": "52353a02def46dce7d235d875bda67ce595a8de4",
            "source_sha256_lf": {
                p: hashlib.sha256(Path(p).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
                for p in paths
            },
            "artifacts": {
                p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(output.iterdir())
            },
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    run(parser.parse_args().output)
