"""Test a single additional range sample on frozen controlled alias pairs."""

import argparse
import hashlib
import math
import platform
from pathlib import Path
from typing import Any

from d4x.experiment import write_json
from d4x.sim import Circle, Config, GroundEnv
from d4x.vision import capture

FIRST_SEED, PAIRS = 28600, 20
OFFSET = math.pi / 32
THRESHOLD_M = 1.5


def fixture(config: Config, seed: int, side: int) -> GroundEnv:
    env = GroundEnv(config)
    env.reset(seed=seed)
    env.x = env.y = config.arena_m / 2
    env.theta = 0.0
    distance = 0.90 + 0.003 * (seed - FIRST_SEED)
    angle = side * OFFSET
    env.obstacles = (
        Circle(
            env.x + distance * math.cos(angle),
            env.y + distance * math.sin(angle),
            0.05,
        ),
    )
    return env


def score(config: Config, seed: int, side: int, action: tuple[float, float]) -> dict[str, Any]:
    env = fixture(config, seed, side)
    step = env.step(action)
    return {
        "action": action,
        "central_range_m": step.observation.ranges_m[1],
        "safety": step.safety,
        "collision": step.collision,
        "distance_m": step.distance_m,
    }


def run(output: Path) -> dict[str, Any]:
    config = Config()
    c = OFFSET / (2 * config.wheel_speed_m_s * config.dt_s / config.wheel_base_m)
    toward_positive, toward_negative = (-c, c), (c, -c)
    output.mkdir(parents=True, exist_ok=False)
    rows = []
    for seed in range(FIRST_SEED, FIRST_SEED + PAIRS):
        worlds = []
        for side, label in ((1, "positive"), (-1, "negative")):
            env = fixture(config, seed, side)
            frame, raw = capture(env, f"added-range-{seed}")
            compact = tuple(frame.channels[-1].values)
            added = env.range_at(OFFSET)
            candidates = {
                "toward_positive": score(config, seed, side, toward_positive),
                "toward_negative": score(config, seed, side, toward_negative),
            }
            oracle_name = max(candidates, key=lambda name: candidates[name]["central_range_m"])
            oracle = candidates[oracle_name]
            augmented_action = toward_negative if added < THRESHOLD_M else toward_positive
            baseline_action = toward_positive
            augmented_name = (
                "toward_positive" if augmented_action == toward_positive else "toward_negative"
            )
            baseline_name = "toward_positive"
            worlds.append(
                {
                    "world": label,
                    "frame": frame.to_dict(),
                    "compact9_normalized": compact,
                    "raw17_m": raw,
                    "added_angle_rad": OFFSET,
                    "added_range_m": added,
                    "augmented_action": augmented_action,
                    "baseline_action": baseline_action,
                    "candidates": candidates,
                    "oracle_action": oracle["action"],
                    "oracle_margin_m": abs(
                        candidates["toward_positive"]["central_range_m"]
                        - candidates["toward_negative"]["central_range_m"]
                    ),
                    "augmented_correct": augmented_name == oracle_name,
                    "baseline_correct": baseline_name == oracle_name,
                    "augmented_regret_m": oracle["central_range_m"]
                    - candidates[augmented_name]["central_range_m"],
                    "baseline_regret_m": oracle["central_range_m"]
                    - candidates[baseline_name]["central_range_m"],
                }
            )
        rows.append(
            {
                "seed": seed,
                "compact9_equal": worlds[0]["compact9_normalized"]
                == worlds[1]["compact9_normalized"],
                "worlds": worlds,
                "added_samples_straddle_threshold": (worlds[0]["added_range_m"] < THRESHOLD_M)
                != (worlds[1]["added_range_m"] < THRESHOLD_M),
                "distinct_oracle_actions": worlds[0]["oracle_action"] != worlds[1]["oracle_action"],
                "both_margins_at_least_0_25m": all(
                    world["oracle_margin_m"] >= 0.25 for world in worlds
                ),
                "both_candidates_accepted_contact_free": all(
                    candidate["safety"] == "accepted"
                    and not candidate["collision"]
                    and candidate["distance_m"] == 0
                    for world in worlds
                    for candidate in world["candidates"].values()
                ),
            }
        )
    worlds = [world for row in rows for world in row["worlds"]]
    structural = all(
        row[name]
        for row in rows
        for name in (
            "compact9_equal",
            "added_samples_straddle_threshold",
            "distinct_oracle_actions",
            "both_margins_at_least_0_25m",
            "both_candidates_accepted_contact_free",
        )
    )
    augmented_correct = sum(world["augmented_correct"] for world in worlds)
    baseline_correct = sum(world["baseline_correct"] for world in worlds)
    report = {
        "controlled_pairs": len(rows),
        "controlled_worlds": len(worlds),
        "layout_ids": [FIRST_SEED, FIRST_SEED + PAIRS - 1],
        "action_magnitude": c,
        "added_angle_rad": OFFSET,
        "augmented_correct_worlds": augmented_correct,
        "baseline_correct_worlds": baseline_correct,
        "augmented_mean_regret_m": math.fsum(w["augmented_regret_m"] for w in worlds) / len(worlds),
        "baseline_mean_regret_m": math.fsum(w["baseline_regret_m"] for w in worlds) / len(worlds),
        "all_structural_checks_passed": structural,
        "gate_passed": structural and augmented_correct == 40 and baseline_correct == 20,
        "natural_scene_frequency_estimated": False,
        "physical_calibration_or_safety_validated": False,
    }
    write_json(output / "pairs.json", rows)
    write_json(output / "report.json", report)
    artifacts = {
        path.name: hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(output.iterdir())
    }
    write_json(
        output / "manifest.json",
        {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "protocol_sha256": hashlib.sha256(
                Path("docs/adr/0030-added-range-observation-action-disambiguation.md").read_bytes()
            ).hexdigest(),
            "lock_sha256": hashlib.sha256(Path("uv.lock").read_bytes()).hexdigest(),
            "source_sha256": {
                path.name: hashlib.sha256(path.read_bytes()).hexdigest()
                for path in sorted(Path(__file__).parent.glob("*.py"))
            },
            "artifacts_sha256": artifacts,
        },
    )
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    print(run(parser.parse_args().output))


if __name__ == "__main__":
    main()
