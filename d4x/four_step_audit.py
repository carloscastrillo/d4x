"""Frozen ADR 0032 horizon audit."""

import argparse
import gzip
import hashlib
import json
import platform
import statistics
from itertools import product
from pathlib import Path
from typing import Any

from d4x.experiment import write_json
from d4x.movement_planning import GOALS
from d4x.reachability_audit import RICH
from d4x.sim import Config, GroundEnv

PLANS = tuple(product(range(len(RICH)), repeat=4))


def summarize(scenes: list[dict[str, Any]]) -> dict[str, Any]:
    """Summarize unique prefixes and full candidates at their own endpoints."""
    modes: dict[str, dict[str, Any]] = {}
    scene_scores: dict[str, list[int]] = {"three": [], "four": []}
    for mode, horizon in (("three", 3), ("four", 4)):
        ceilings, errors, incidents, censored = 0, [], 0, 0
        for scene in scenes:
            candidates = scene["candidates"]
            selected = candidates[::7] if horizon == 3 else candidates
            safe = [
                c
                for c in selected
                if len(c[1]) >= horizon
                and all(s[2] == "accepted" and not s[3] for s in c[1][:horizon])
            ]
            incidents += len(selected) - len(safe)
            ranges = [c[1][horizon - 1][4] for c in selected if len(c[1]) >= horizon]
            censored += bool(ranges) and all(value == 2.0 for value in ranges)
            score = 0
            for goal in GOALS:
                best = min(abs(c[1][horizon - 1][4] - goal) for c in safe)
                errors.append(best)
                score += best <= 0.1
            ceilings += score
            scene_scores[mode].append(score)
        modes[mode] = {
            "ceiling_count": ceilings,
            "mean_best_safe_error_m": statistics.mean(errors),
            "candidate_incidents": incidents,
            "all_endpoints_capped_scenes": censored,
        }
    wins = sum(b > a for a, b in zip(scene_scores["three"], scene_scores["four"], strict=True))
    gain = modes["four"]["ceiling_count"] - modes["three"]["ceiling_count"]
    return {
        "scene_count": len(scenes),
        "query_count": len(scenes) * len(GOALS),
        "candidates_per_scene": {"three": 343, "four": 2401},
        "modes": modes,
        "audited_steps": sum(len(c[1]) for s in scenes for c in s["candidates"]),
        "scene_wins_four": wins,
        "ceiling_gain": gain,
        "nondecreasing_each_scene": all(
            b >= a for a, b in zip(scene_scores["three"], scene_scores["four"], strict=True)
        ),
        "gate_passed": gain >= 6 and wins >= 12,
        "physical_validation": False,
    }


def run(output: Path, seeds: range = range(28900, 28920)) -> dict[str, Any]:
    """Retain complete compact action-index and step evidence without overwriting."""
    output.mkdir(parents=True, exist_ok=False)
    env = GroundEnv(Config(max_steps=4))
    scenes = []
    for seed in seeds:
        candidates = []
        for plan in PLANS:
            env.reset(seed=seed)
            steps = []
            for index in plan:
                step = env.step(RICH[index])
                steps.append(
                    [
                        step.proposed,
                        step.executed,
                        step.safety,
                        step.collision,
                        step.observation.ranges_m[1],
                    ]
                )
                if step.terminated and step.safety == "rejected":
                    break
                if step.terminated:
                    raise ValueError("Unexpected simulator termination")
            candidates.append([plan, steps])
        scenes.append({"seed": seed, "candidates": candidates})
    report = summarize(scenes)
    evidence = json.dumps(
        {
            "actions": RICH,
            "step_fields": ["proposed", "executed", "safety", "collision", "observed_m"],
            "scenes": scenes,
        },
        separators=(",", ":"),
        allow_nan=False,
    ).encode()
    (output / "scenes.json.gz").write_bytes(gzip.compress(evidence, mtime=0))
    write_json(output / "report.json", report)

    def digest(path: Path) -> str:
        return hashlib.sha256(path.read_bytes()).hexdigest()

    write_json(
        output / "manifest.json",
        {
            "python": platform.python_version(),
            "protocol_sha256": digest(Path("docs/adr/0032-four-step-reachability.md")),
            "lock_sha256": digest(Path("uv.lock")),
            "source_sha256": {p.name: digest(p) for p in sorted(Path("d4x").glob("*.py"))},
            "artifacts_sha256": {p.name: digest(p) for p in sorted(output.iterdir())},
        },
    )
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    print(run(parser.parse_args().output))


if __name__ == "__main__":
    main()
