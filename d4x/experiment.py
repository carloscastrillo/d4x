"""Run paired offline baselines and export metrics, transitions and episode SVGs."""

import argparse
import csv
import hashlib
import json
import math
import platform
import statistics
import sys
import tomllib
from collections.abc import Callable
from dataclasses import asdict
from pathlib import Path
from typing import Any

from d4x.policies import RandomPolicy, heuristic
from d4x.sim import Action, Config, GroundEnv, Observation

METRICS = ("coverage_fraction", "collision_steps", "distance_m", "energy_j")


def validate_seeds(seeds: Any) -> list[int]:
    if (
        not isinstance(seeds, list)
        or len(seeds) < 5
        or any(type(seed) is not int or seed < 0 for seed in seeds)
        or len(set(seeds)) != len(seeds)
    ):
        raise ValueError("Provide at least five distinct nonnegative integer seeds")
    return seeds


def write_json(path: Path, value: object) -> None:
    path.write_text(
        json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def render_episode(env: GroundEnv, points: list[tuple[float, float]], path: Path) -> None:
    """Export truth trajectory and finite robot footprints without browser dependencies."""
    size = env.config.arena_m
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}" '
        'width="720" height="720">',
        "<title>D4X simulated trajectory: blue path, start green, end red</title>",
        f'<rect width="{size}" height="{size}" fill="white" stroke="black" stroke-width="0.03"/>',
    ]
    parts.extend(
        f'<circle cx="{o.x}" cy="{o.y}" r="{o.radius}" fill="#555"/>' for o in env.obstacles
    )
    coordinates = " ".join(f"{x},{y}" for x, y in points)
    parts.append(
        f'<polyline points="{coordinates}" fill="none" stroke="#2864dc" stroke-width="0.025"/>'
    )
    for (x, y), color in ((points[0], "#11804b"), (points[-1], "#c52e32")):
        parts.append(
            f'<circle cx="{x}" cy="{y}" r="{env.config.radius_m}" '
            f'fill="none" stroke="{color}" stroke-width="0.035"/>'
        )
    parts.append("</svg>")
    path.write_text("\n".join(parts) + "\n", encoding="utf-8", newline="\n")


def run(config_path: Path, output: Path) -> dict[str, object]:
    """Evaluate both controls on matched scenes and preserve raw evidence.

    Args:
        config_path (Path): Frozen TOML configuration with at least five distinct seeds.
        output (Path): New directory; existing evidence must never be overwritten.

    Returns:
        (dict): Descriptive summary across independent scene seeds.
    """
    document = tomllib.loads(config_path.read_text(encoding="utf-8"))
    if set(document) != {"seeds", "environment"}:
        raise ValueError("Expected exactly seeds and environment in configuration")
    seeds = validate_seeds(document["seeds"])
    config = Config(**document["environment"])
    output.mkdir(parents=True, exist_ok=False)
    rows: list[dict[str, str | int | float]] = []
    for seed in seeds:
        for name in ("random", "heuristic"):
            env = GroundEnv(config)
            observation = env.reset(seed=seed)
            policy: Callable[[Observation], Action] = (
                RandomPolicy(seed) if name == "random" else heuristic
            )
            points = [(env.x, env.y)]
            visited = {(int(env.x / 0.5), int(env.y / 0.5))}
            distance, energy, collisions = 0.0, 0.0, 0
            with (output / f"{name}-{seed}.jsonl").open("w", encoding="utf-8", newline="\n") as log:
                while not env.done:
                    before = observation
                    truth_before = (env.x, env.y, env.theta)
                    step = env.step(policy(observation))
                    observation = step.observation
                    record = {
                        "schema_version": 1,
                        "seed": seed,
                        "policy": name,
                        "observation": asdict(before),
                        "result": asdict(step),
                        "truth_before": truth_before,
                        "truth_after": (env.x, env.y, env.theta),
                    }
                    log.write(json.dumps(record, sort_keys=True, allow_nan=False) + "\n")
                    points.append((env.x, env.y))
                    visited.add((int(env.x / 0.5), int(env.y / 0.5)))
                    distance += step.distance_m
                    energy += step.energy_used_j
                    collisions += step.collision
            rows.append(
                {
                    "seed": seed,
                    "policy": name,
                    "steps": env.steps,
                    "coverage_fraction": len(visited) / math.ceil(config.arena_m / 0.5) ** 2,
                    "collision_steps": collisions,
                    "distance_m": distance,
                    "energy_j": energy,
                    "termination": step.reason,
                }
            )
            render_episode(env, points, output / f"{name}-{seed}.svg")
    with (output / "episodes.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    by_policy: dict[str, object] = {}
    paired: dict[str, object] = {}
    for metric in METRICS:
        values = {
            name: [float(r[metric]) for r in rows if r["policy"] == name]
            for name in ("random", "heuristic")
        }
        for name, samples in values.items():
            by_policy[f"{name}.{metric}"] = {
                "mean": statistics.mean(samples),
                "sample_sd": statistics.stdev(samples),
            }
        differences = [h - r for h, r in zip(values["heuristic"], values["random"], strict=True)]
        mean, sd = statistics.mean(differences), statistics.stdev(differences)
        # shortcut: fixed t critical value for n=5 only; add a statistics library for other n.
        interval = 2.7764451051977987 * sd / len(seeds) ** 0.5 if len(seeds) == 5 else None
        paired[metric] = {
            "differences": differences,
            "mean": mean,
            "sample_sd": sd,
            "descriptive_t95": [mean - interval, mean + interval] if interval is not None else None,
        }
    summary: dict[str, object] = {
        "schema_version": 1,
        "seeds": seeds,
        "episodes": len(rows),
        "by_policy": by_policy,
        "paired_heuristic_minus_random": paired,
        "learning_claim": False,
    }
    write_json(output / "summary.json", summary)
    sources = {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(Path(__file__).parent.glob("*.py"))
    }
    artifacts = {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(output.iterdir())
    }
    write_json(
        output / "manifest.json",
        {
            "schema_version": 1,
            "python": sys.version,
            "platform": platform.platform(),
            "config": document,
            "config_sha256": hashlib.sha256(config_path.read_bytes()).hexdigest(),
            "source_sha256": sources,
            "artifacts_sha256": artifacts,
        },
    )
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("experiments/baseline.toml"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    summary = run(args.config, args.output)
    print(json.dumps(summary, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
