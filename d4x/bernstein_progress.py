"""Preregistered observable progress sensitivity on synthetic fixed scenes."""

import argparse
import hashlib
import math
import platform
from pathlib import Path
from typing import Any, cast

import numpy as np

from d4x.experiment import write_json
from d4x.memory import checked
from d4x.observable_progress import summary
from d4x.progress import certify
from d4x.sim import Config, GroundEnv


def bernstein(
    old: tuple[float, ...],
    new: tuple[float, ...],
    targets: tuple[tuple[float, ...], ...],
    sensor_range: float,
    delta: float,
) -> dict[str, float | int]:
    """Lower bound for frozen predictions and independent IID bounded readings."""
    if (
        len(targets) < 2
        or not math.isfinite(sensor_range)
        or sensor_range <= 0
        or not 0 < delta < 1
    ):
        raise ValueError("Need at least two targets, positive finite range and delta in (0,1)")
    prior = checked(old, (3,), (0, sensor_range)) / sensor_range
    fitted = checked(new, (3,), (0, sensor_range)) / sensor_range
    measured = checked(targets, (len(targets), 3), (0, sensor_range)) / sensor_range
    gains = np.mean((prior - measured) ** 2 - (fitted - measured) ** 2, axis=1)
    gain = float(np.mean(gains))
    variance = float(np.var(gains, ddof=1))
    width = float(2 * np.sum(np.abs(prior - fitted)) / 3)
    log = math.log(2 / delta)
    radius = math.sqrt(2 * variance * log / len(gains)) + 7 * width * log / (3 * (len(gains) - 1))
    lower = gain - radius
    return {
        "validation_count": len(gains),
        "empirical_gain": gain,
        "sample_variance": variance,
        "range_width": width,
        "radius": radius,
        "lower_bound": lower,
        "progress_signal": max(0.0, lower),
    }


def observe(seed: int, domain: str, clean: np.ndarray, count: int) -> np.ndarray:
    key = hashlib.sha256(f"d4x-bernstein-progress-v1:{seed}:{domain}".encode()).digest()
    rng = np.random.default_rng(int.from_bytes(key[:8], "big"))
    return cast(np.ndarray, np.clip(clean + rng.uniform(-0.06, 0.06, (count, 3)), 0, 2))


def git_blob(path: Path) -> str:
    data = path.read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()


def run(output: Path) -> dict[str, Any]:
    output.mkdir(parents=True, exist_ok=False)
    records = []
    for seed in range(29600, 29620):
        env = GroundEnv(Config(max_steps=1))
        initial = env.reset(seed=seed).ranges_m
        step = env.step((0.7, 0.7))
        clean = np.array(step.observation.ranges_m)
        old_samples = observe(seed, "old", clean, 1)
        training = observe(seed, "train", clean, 128)
        old, fitted = old_samples[0], training.mean(axis=0)
        positive = np.clip(fitted + np.where(fitted <= 1, 0.12, -0.12), 0, 2)
        test = observe(seed, "test", clean, 8192)
        targets = tuple(map(tuple, test))
        pairs = (
            ("forward", old, fitted),
            ("positive", positive, fitted),
            ("identity", fitted, fitted),
            ("reverse", fitted, old),
        )
        certificates = {
            name: {
                "bernstein": bernstein(tuple(prior), tuple(after), targets, 2, 0.05 / 80),
                "hoeffding": certify(tuple(prior), tuple(after), targets, 2, 0.05 / 80),
            }
            for name, prior, after in pairs
        }
        # Exact clipped-uniform expectation is audit-only and never enters fitting/certification.
        mean = clean + np.maximum(0.06 - clean, 0) ** 2 / 0.24
        mean -= np.maximum(clean + 0.06 - 2, 0) ** 2 / 0.24
        comparisons = {}
        for name, prior, after in pairs:
            exact = float(np.mean(prior**2 - after**2 - 2 * mean * (prior - after)) / 4)
            comparisons[name] = {
                "old": prior.tolist(),
                "new": after.tolist(),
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
    names = ("forward", "positive", "identity", "reverse")
    counts = {
        name: sum(
            r["comparisons"][name]["certificate"]["bernstein"]["progress_signal"] > 0
            for r in records
        )
        for name in names
    }
    report = {
        "certified": counts,
        "cases_per_control": len(records),
        "primary_pass": counts["forward"] >= 12
        and counts["positive"] >= 16
        and counts["identity"] == 0
        and counts["forward"]
        - sum(
            r["comparisons"]["forward"]["certificate"]["hoeffding"]["progress_signal"] > 0
            for r in records
        )
        >= 3
        and all(
            not (
                r["comparisons"][name]["exact_gain"] <= 0
                and r["comparisons"][name]["certificate"]["bernstein"]["progress_signal"] > 0
            )
            for r in records
            for name in ("forward", "reverse")
        ),
        "hoeffding_forward": sum(
            r["comparisons"]["forward"]["certificate"]["hoeffding"]["progress_signal"] > 0
            for r in records
        ),
        "true_improvements": {
            name: sum(r["comparisons"][name]["exact_gain"] > 0 for r in records) for name in names
        },
        "false_positives": {
            name: sum(
                r["comparisons"][name]["exact_gain"] <= 0
                and r["comparisons"][name]["certificate"]["bernstein"]["progress_signal"] > 0
                for r in records
            )
            for name in names
        },
        "bound_violations": sum(
            c["certificate"]["bernstein"]["lower_bound"] > c["exact_gain"] + 1e-12
            for r in records
            for c in r["comparisons"].values()
        ),
        "collisions": sum(r["collision"] for r in records),
    }
    write_json(output / "records.json", records)
    write_json(output / "report.json", report)
    files = [
        Path("docs/adr/0035-empirical-bernstein-progress.md"),
        Path("uv.lock"),
        *sorted(Path("d4x").glob("*.py")),
    ]
    write_json(
        output / "manifest.json",
        {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "sources": {p.as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in files},
            "git_blobs": {p.as_posix(): git_blob(p) for p in files},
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
