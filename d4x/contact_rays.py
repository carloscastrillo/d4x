"""Compare nested ideal rays on identical forward trajectories."""

import argparse
import hashlib
import math
import platform
import random
import socket
from pathlib import Path
from typing import Any

from d4x.experiment import write_json
from d4x.sim import Config, GroundEnv
from d4x.vision import ANGLES

COMMANDS = ((1.0, 1.0), (0.5, 1.0), (1.0, 0.5))
ANGLES9 = ANGLES[::2]


def collect(seed: int, command: tuple[float, float]) -> list[dict[str, Any]]:
    """Record predecision scores and the next interval's first-contact label."""
    env = GroundEnv(Config(dt_s=0.05, max_steps=200))
    env.reset(seed=seed)
    rows = []
    for interval in range(100):
        nine = tuple(env.range_at(angle) for angle in ANGLES9)
        legacy = env.observe().ranges_m
        if legacy != (nine[0], nine[4], nine[8]):
            raise RuntimeError("Nested ray measurements differ at common angles")
        collision = False
        safety = []
        for _ in range(2):
            step = env.step(command)
            safety.append(step.safety)
            collision |= step.collision
            if collision or env.done:
                break
        rows.append(
            {
                "scene": seed,
                "command": command,
                "interval": interval,
                "three": min(legacy),
                "nine": min(nine),
                "contact": collision,
                "safety": safety,
            }
        )
        if collision or env.done:
            break
    return rows


def threshold(rows: list[dict[str, Any]], profile: str) -> float:
    """Choose a conservative threshold using calibration negatives only."""
    negatives = sorted(row[profile] for row in rows if not row["contact"])
    if not negatives:
        raise ValueError("Calibration requires negative intervals")
    return float(negatives[math.floor(0.05 * len(negatives))])


def counts(rows: list[dict[str, Any]], profile: str, cutoff: float) -> dict[str, int]:
    """Count positives, negatives and their interventions."""
    positives = [r for r in rows if r["contact"]]
    negatives = [r for r in rows if not r["contact"]]
    return {
        "positive": len(positives),
        "negative": len(negatives),
        "tp": sum(r[profile] < cutoff for r in positives),
        "fp": sum(r[profile] < cutoff for r in negatives),
    }


def report(rows: list[dict[str, Any]], cutoffs: dict[str, float]) -> dict[str, Any]:
    """Summarize paired held-out windows and scene-cluster uncertainty."""
    totals = {p: counts(rows, p, cutoffs[p]) for p in ("three", "nine")}

    def rates(c: dict[str, int]) -> tuple[float, float]:
        return (
            c["tp"] / c["positive"] if c["positive"] else 0.0,
            c["fp"] / c["negative"] if c["negative"] else 0.0,
        )

    scene_rows = {s: [r for r in rows if r["scene"] == s] for s in range(65300, 65320)}
    scene_counts = {
        s: {p: counts(rs, p, cutoffs[p]) for p in cutoffs} for s, rs in scene_rows.items()
    }
    differences = [c["nine"]["tp"] - c["three"]["tp"] for c in scene_counts.values()]
    rng = random.Random(57046)
    bootstrap = []
    scenes = list(scene_counts.values())
    for _ in range(2000):
        sample = rng.choices(scenes, k=len(scenes))
        positives = sum(c["three"]["positive"] for c in sample)
        if positives:
            bootstrap.append(sum(c["nine"]["tp"] - c["three"]["tp"] for c in sample) / positives)
    bootstrap.sort()
    three_tpr, three_fpr = rates(totals["three"])
    nine_tpr, nine_fpr = rates(totals["nine"])
    positive_scenes = sum(c["three"]["positive"] > 0 for c in scenes)
    sparse = totals["three"]["positive"] < 20 or positive_scenes < 10
    return {
        "thresholds": cutoffs,
        "counts": totals,
        "rates": {
            "three": {"tpr": three_tpr, "fpr": three_fpr},
            "nine": {"tpr": nine_tpr, "fpr": nine_fpr},
        },
        "tpr_difference": nine_tpr - three_tpr,
        "bootstrap_95_percentile": [
            bootstrap[int(0.025 * (len(bootstrap) - 1))],
            bootstrap[int(0.975 * (len(bootstrap) - 1))],
        ]
        if bootstrap
        else None,
        "positive_scenes": positive_scenes,
        "scene_wins_losses_ties": [
            sum(d > 0 for d in differences),
            sum(d < 0 for d in differences),
            sum(d == 0 for d in differences),
        ],
        "sparse": sparse,
        "gate_passed": bool(
            not sparse
            and totals["three"]["negative"]
            and nine_tpr - three_tpr >= 0.10
            and three_fpr <= 0.05
            and nine_fpr <= 0.05
        ),
        "safety_counts": {
            status: sum(r["safety"].count(status) for r in rows)
            for status in ("accepted", "clipped", "rejected")
        },
        "scenes": scene_counts,
    }


def run(output: Path) -> dict[str, Any]:
    """Run calibration then the disjoint frozen held-out evaluation."""
    output.mkdir(parents=True, exist_ok=False)
    calibration = [r for s in range(65200, 65220) for cmd in COMMANDS for r in collect(s, cmd)]
    cutoffs = {p: threshold(calibration, p) for p in ("three", "nine")}
    heldout = [r for s in range(65300, 65320) for cmd in COMMANDS for r in collect(s, cmd)]
    result = report(heldout, cutoffs)
    result["calibration_counts"] = {p: counts(calibration, p, cutoffs[p]) for p in cutoffs}
    write_json(output / "calibration.json", calibration)
    write_json(output / "heldout.json", heldout)
    write_json(output / "report.json", result)
    paths = [
        Path("d4x/contact_rays.py"),
        Path("d4x/experiment.py"),
        Path("pyproject.toml"),
        Path("d4x/sim.py"),
        Path("d4x/vision.py"),
        Path("docs/adr/0057-tra46-contact-ray-coverage.md"),
        Path("uv.lock"),
    ]
    write_json(
        output / "manifest.json",
        {
            "python_version": platform.python_version(),
            "inputs_sha256_lf": {
                p.as_posix(): hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
                for p in paths
            },
            "artifacts_sha256": {
                p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(output.iterdir())
            },
        },
    )
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    def deny(*args: Any, **kwargs: Any) -> Any:
        raise RuntimeError("Network disabled for offline replay")

    socket.socket = deny  # type: ignore[misc, assignment]
    socket.create_connection = deny
    socket.getaddrinfo = deny
    print(run(args.output))


if __name__ == "__main__":
    main()
