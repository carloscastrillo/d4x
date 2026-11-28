"""Compare paired progress under controlled mismatch and measurement noise."""

import argparse
import hashlib
import math
import platform
from pathlib import Path
from typing import Any, cast

import numpy as np

from d4x.aliasing import Vector
from d4x.experiment import write_json
from d4x.progress import certify
from d4x.sim import Config, GroundEnv


def draws(seed: int, domain: str, clean: np.ndarray, count: int) -> np.ndarray:
    key = hashlib.sha256(f"d4x-noise-v1:{seed}:{domain}".encode()).digest()
    rng = np.random.default_rng(int.from_bytes(key[:8], "big"))
    return cast(np.ndarray, np.clip(clean + 0.06 * (2 * rng.integers(0, 2, (count, 3)) - 1), 0, 2))


def risk(prediction: np.ndarray, low: np.ndarray, high: np.ndarray) -> float:
    return float(np.mean(((prediction - low) ** 2 + (prediction - high) ** 2) / 2) / 4)


def bounded_certificate(
    old: np.ndarray, new: np.ndarray, outcomes: tuple[Vector, ...]
) -> dict[str, float | int]:
    """Apply the preregistered synthetic support assumption to paired MSE."""
    result = certify(tuple(old), tuple(new), outcomes, 2, 0.05 / 40)
    width = float(2 / 3 * np.sum(np.abs(old / 2 - new / 2)) * 0.06)
    radius = width * math.sqrt(math.log(40 / 0.05) / (2 * len(outcomes)))
    result.update(range_width=width, radius=radius, lower_bound=result["empirical_gain"] - radius)
    result["progress_signal"] = max(0.0, result["lower_bound"])
    return result


def run(output: Path) -> dict[str, Any]:
    output.mkdir(parents=True, exist_ok=False)
    records = []
    for seed in range(28800, 28820):
        env = GroundEnv(Config(max_steps=1))
        initial = env.reset(seed=seed).ranges_m
        step = env.step((0.7, 0.7))
        clean = np.array(step.observation.ranges_m)
        low, high = np.clip(clean - 0.06, 0, 2), np.clip(clean + 0.06, 0, 2)
        mean = (low + high) / 2
        train = draws(seed, "train", clean, 128)
        fitted = train.mean(axis=0)
        test = draws(seed, "test", clean, 512)
        outcomes = tuple(map(tuple, test))
        comparisons = {}
        for name, old in (("mismatch", np.clip(mean + 0.12, 0, 2)), ("noise", mean)):
            certificate = bounded_certificate(old, fitted, outcomes)
            full_cube = certify(tuple(old), tuple(fitted), outcomes, 2, 0.05 / 40)
            comparisons[name] = {
                "old": old.tolist(),
                "certificate": certificate,
                "full_cube_certificate": full_cube,
                "exact_gain": risk(old, low, high) - risk(fitted, low, high),
            }
        records.append(
            {
                "seed": seed,
                "initial": initial,
                "action": [0.7, 0.7],
                "executed": step.executed,
                "collision": step.collision,
                "clean_next": clean.tolist(),
                "population_low": low.tolist(),
                "population_high": high.tolist(),
                "population_mean": mean.tolist(),
                "residual_mse": float(np.mean((high - low) ** 2) / 16),
                "training": train.tolist(),
                "fitted": fitted.tolist(),
                "test": test.tolist(),
                "comparisons": comparisons,
            }
        )
    counts = {
        name: sum(r["comparisons"][name]["certificate"]["progress_signal"] > 0 for r in records)
        for name in ("mismatch", "noise")
    }
    violations = sum(
        c["certificate"]["lower_bound"] > c["exact_gain"] + 1e-12
        for r in records
        for c in r["comparisons"].values()
    )
    report = {
        "certified": counts,
        "full_cube_certified": {
            name: sum(
                r["comparisons"][name]["full_cube_certificate"]["progress_signal"] > 0
                for r in records
            )
            for name in ("mismatch", "noise")
        },
        "cases_per_control": len(records),
        "primary_pass": counts["mismatch"] >= 16 and counts["noise"] <= 2,
        "bound_violations": violations,
        "min_residual_mse": min(r["residual_mse"] for r in records),
        "collisions": sum(r["collision"] for r in records),
    }
    write_json(output / "records.json", records)
    write_json(output / "report.json", report)
    files = [
        Path("docs/adr/0031-bounded-noise-sensitivity.md"),
        Path("uv.lock"),
        *sorted(Path("d4x").glob("*.py")),
    ]
    write_json(
        output / "manifest.json",
        {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "sources": {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in files},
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
