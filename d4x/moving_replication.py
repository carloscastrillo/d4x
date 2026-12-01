"""Frozen matched replication of moving-scene prediction scores."""

import argparse
import hashlib
import json
import platform
from pathlib import Path
from typing import Any

from d4x.episode_progress import H, fit
from d4x.moving_noise import compare, reading, rng_for, trajectory
from d4x.state_conditioned_progress import bin_index, fit_bins


def screen(record: dict[str, Any], correction: list[list[list[float]]]) -> dict[str, Any]:
    positive_rng = rng_for(record["seed"], "replication-positive")
    null_rng = rng_for(record["seed"], "replication-null")
    values = []
    for t in range(H):
        for c in range(3):
            x = record["observations"][t][c]
            raw = x + correction[t][c][bin_index(x)]
            q = max(0.0, min(1.0, raw))
            p = min(1.0, q + 0.06)
            d = min(0.06, q, 1 - q)
            truth = record["clean_m"][t + 1][c]
            positive = [reading((truth,), positive_rng)[0] for _ in range(16)]
            null = [reading((2 * q,), null_rng)[0] for _ in range(16)]
            values.append(
                {
                    "q": q,
                    "p": p,
                    "d": d,
                    "raw_q": raw,
                    "truth_m": truth,
                    "positive": positive,
                    "null": null,
                    "clean_gain": compare(p, q, truth / 2),
                }
            )
    result: dict[str, Any] = {
        "seed": record["seed"],
        "values": values,
        "clean_gain": sum(v["clean_gain"] for v in values) / len(values),
        "null_energy": sum(v["d"] ** 2 for v in values),
    }
    for size in (1, 16):
        result[str(size)] = {
            "gain": sum(compare(v["p"], v["q"], x) for v in values for x in v["positive"][:size])
            / (len(values) * size),
            "null_gain": sum(
                compare(v["q"] - v["d"], v["q"] + v["d"], x)
                for v in values
                for x in v["null"][:size]
            )
            / (len(values) * size),
            "identity_gain": sum(
                compare(v["q"], v["q"], x) for v in values for x in v["positive"][:size]
            )
            / (len(values) * size),
        }
    result["matched_delta"] = {
        key: result["16"][key] - result["1"][key] for key in ("gain", "null_gain", "identity_gain")
    }
    return result


def run(output: Path) -> None:
    output.mkdir(parents=True, exist_ok=False)
    train = [trajectory(i) for i in range(63800, 63825)]
    test = [trajectory(i) for i in range(63825, 63850)]
    episodes = [r["observations"] for r in train]
    pooled = fit(episodes)
    correction, counts = fit_bins(episodes, pooled)
    screens = [screen(r, correction) for r in test]
    clean = sum(s["clean_gain"] > 0 for s in screens)
    energy = sum(s["null_energy"] > 0 for s in screens)

    def counts_at(threshold: float, size: str) -> dict[str, Any]:
        return {
            "positive": sum(s[size]["gain"] > threshold for s in screens),
            "false_alarm": sum(s[size]["null_gain"] > threshold for s in screens),
            "identity": sum(s[size]["identity_gain"] > threshold for s in screens),
            "mean_gain": sum(s[size]["gain"] for s in screens) / 25,
            "mean_null_gain": sum(s[size]["null_gain"] for s in screens) / 25,
        }

    sensitivity = {
        str(t): {size: counts_at(t, size) for size in ("1", "16")} for t in (0.0, 0.0005, 0.001)
    }
    one, batch = sensitivity["0.0005"]["1"], sensitivity["0.0005"]["16"]

    def gate(a: dict[str, Any]) -> bool:
        return bool(
            a["positive"] >= 20
            and clean >= 20
            and a["false_alarm"] <= 5
            and a["identity"] == 0
            and energy >= 20
        )

    report = {
        "sensitivity": sensitivity,
        "clean_positive": clean,
        "nondegenerate_scenes": energy,
        "mean_clean_gain": sum(s["clean_gain"] for s in screens) / 25,
        "single_gate": gate(one),
        "batch_gate": gate(batch),
        "replication_gate": gate(batch)
        and batch["false_alarm"] < one["false_alarm"]
        and batch["positive"] >= one["positive"] - 1,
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
        "scored_samples_per_scene_per_control": {"1": 18, "16": 288},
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
        "d4x/moving_replication.py",
        "d4x/moving_noise.py",
        "d4x/episode_progress.py",
        "d4x/state_conditioned_progress.py",
        "d4x/sim.py",
        "docs/adr/0050-moving-observation-replication.md",
        "uv.lock",
        "pyproject.toml",
    ]
    write(
        "manifest.json",
        {
            "python": platform.python_version(),
            "preregistration": "38c4876f8f5ac1a3cfc2bbb3bc685e1a3285bdbe",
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
