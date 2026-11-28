"""Preregistered observable progress sensitivity on synthetic fixed scenes."""

import argparse
import hashlib
import platform
from pathlib import Path
from typing import Any, cast

import numpy as np

from d4x.experiment import write_json
from d4x.progress import certify
from d4x.sim import Config, GroundEnv


def observe(seed: int, domain: str, clean: np.ndarray, count: int) -> np.ndarray:
    key = hashlib.sha256(f"d4x-observable-progress-v1:{seed}:{domain}".encode()).digest()
    rng = np.random.default_rng(int.from_bytes(key[:8], "big"))
    return cast(np.ndarray, np.clip(clean + rng.uniform(-0.06, 0.06, (count, 3)), 0, 2))


def summary(samples: np.ndarray) -> dict[str, Any]:
    return {
        "count": len(samples),
        "mean": samples.mean(axis=0).tolist(),
        "mean_square": (samples**2).mean(axis=0).tolist(),
        "sha256_float64_le": hashlib.sha256(samples.astype("<f8").tobytes()).hexdigest(),
    }


def run(output: Path) -> dict[str, Any]:
    output.mkdir(parents=True, exist_ok=False)
    records = []
    for seed in range(29500, 29520):
        env = GroundEnv(Config(max_steps=1))
        initial = env.reset(seed=seed).ranges_m
        step = env.step((0.7, 0.7))
        clean = np.array(step.observation.ranges_m)
        old_samples = observe(seed, "old", clean, 1)
        training = observe(seed, "train", clean, 128)
        old, fitted = old_samples[0], training.mean(axis=0)
        positive = np.clip(fitted + np.where(fitted <= 1, 0.12, -0.12), 0, 2)
        test = observe(seed, "test", clean, 65536)
        targets = tuple(map(tuple, test))
        certificates = {
            name: certify(tuple(prior), tuple(fitted), targets, 2, 0.05 / 60)
            for name, prior in (("empirical", old), ("positive", positive), ("identity", fitted))
        }
        # Exact clipped-uniform expectation is audit-only and never enters fitting/certification.
        mean = clean + np.maximum(0.06 - clean, 0) ** 2 / 0.24
        mean -= np.maximum(clean + 0.06 - 2, 0) ** 2 / 0.24
        comparisons = {}
        for name, prior in (("empirical", old), ("positive", positive), ("identity", fitted)):
            exact = float(np.mean(prior**2 - fitted**2 - 2 * mean * (prior - fitted)) / 4)
            comparisons[name] = {
                "old": prior.tolist(),
                "certificate": certificates[name],
                "exact_gain": exact,
            }
        records.append(
            {
                "seed": seed,
                "initial": initial,
                "action": [0.7, 0.7],
                "executed": step.executed,
                "collision": step.collision,
                "clean_next_audit": clean.tolist(),
                "conditional_mean_audit": mean.tolist(),
                "old_samples": summary(old_samples),
                "training": summary(training),
                "holdout": summary(test),
                "fitted": fitted.tolist(),
                "comparisons": comparisons,
            }
        )
    names = ("empirical", "positive", "identity")
    counts = {
        name: sum(r["comparisons"][name]["certificate"]["progress_signal"] > 0 for r in records)
        for name in names
    }
    report = {
        "certified": counts,
        "cases_per_control": len(records),
        "primary_pass": counts["empirical"] >= 12
        and counts["positive"] >= 16
        and counts["identity"] == 0,
        "true_improvements": {
            name: sum(r["comparisons"][name]["exact_gain"] > 0 for r in records) for name in names
        },
        "false_positives": {
            name: sum(
                r["comparisons"][name]["exact_gain"] <= 0
                and r["comparisons"][name]["certificate"]["progress_signal"] > 0
                for r in records
            )
            for name in names
        },
        "bound_violations": sum(
            c["certificate"]["lower_bound"] > c["exact_gain"] + 1e-12
            for r in records
            for c in r["comparisons"].values()
        ),
        "collisions": sum(r["collision"] for r in records),
    }
    write_json(output / "records.json", records)
    write_json(output / "report.json", report)
    files = [
        Path("docs/adr/0034-observable-progress.md"),
        Path("uv.lock"),
        *sorted(Path("d4x").glob("*.py")),
    ]
    write_json(
        output / "manifest.json",
        {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "sources": {p.as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in files},
            "artifacts": {
                p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(output.iterdir())
            },
        },
    )
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    print(run(parser.parse_args().output))
