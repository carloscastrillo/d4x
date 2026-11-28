"""Preregistered moving-episode predictive progress (ADR 0037)."""

import argparse
import hashlib
import json
import math
import random
from pathlib import Path

from d4x.sim import Config, GroundEnv

COMMANDS = ((0.7, 0.7), (0.7, 0.7), (-0.5, 0.5), (0.4, 0.8), (0.8, 0.4), (0.7, 0.7))
H = len(COMMANDS)


def episode(seed: int) -> tuple[list[tuple[float, ...]], dict[str, int]]:
    rng = random.Random(
        int.from_bytes(hashlib.sha256(f"d4x-tra55-episode-v1:{seed}".encode()).digest(), "big")
    )
    env = GroundEnv(Config(max_steps=H))
    counts: dict[str, int] = {}

    def reading(ranges: tuple[float, ...]) -> tuple[float, ...]:
        return tuple(max(0.0, min(2.0, x + rng.uniform(-0.06, 0.06))) / 2 for x in ranges)

    observations = [reading(env.reset(seed=seed).ranges_m)]
    ended = False
    for command in COMMANDS:
        if ended:
            observations.append(observations[-1])
            continue
        step = env.step(command)
        observations.append(reading(step.observation.ranges_m))
        for event in (
            f"safety:{step.safety}",
            f"reason:{step.reason}",
            f"collision:{step.collision}",
            f"terminated:{step.terminated}",
            f"truncated:{step.truncated}",
        ):
            counts[event] = counts.get(event, 0) + 1
        ended = step.terminated or step.truncated
        if ended and len(observations) < H + 1:
            counts["early_end"] = counts.get("early_end", 0) + 1
    return observations, counts


def fit(episodes: list[list[tuple[float, ...]]]) -> list[list[float]]:
    return [
        [sum(o[t + 1][c] - o[t][c] for o in episodes) / len(episodes) for c in range(3)]
        for t in range(H)
    ]


def gains(obs: list[tuple[float, ...]], delta: list[list[float]]) -> tuple[float, float]:
    old = new = 0.0
    for t in range(H):
        for c in range(3):
            p, y = obs[t][c], obs[t + 1][c]
            q = max(0.0, min(1.0, p + delta[t][c]))
            old += (p - y) ** 2 / (3 * H)
            new += (q - y) ** 2 / (3 * H)
    return old, new


def bound(values: list[float], width: float) -> float:
    if len(values) < 2:
        raise ValueError("at least two independent episodes required")
    mean = sum(values) / len(values)
    if width == 0:
        return mean
    variance = sum((v - mean) ** 2 for v in values) / (len(values) - 1)
    log = math.log(2 / 0.05)
    return (
        mean
        - math.sqrt(2 * variance * log / len(values))
        - 7 * width * log / (3 * (len(values) - 1))
    )


def run() -> dict[str, object]:
    train_runs = [episode(seed) for seed in range(29900, 30156)]
    train = [obs for obs, _ in train_runs]
    train_incidents: dict[str, int] = {}
    for _, counts in train_runs:
        for key, value in counts.items():
            train_incidents[key] = train_incidents.get(key, 0) + value
    delta = fit(train)
    width = 4 / (3 * H) * sum(abs(x) for row in delta for x in row)
    old_losses, new_losses = [], []
    incidents: dict[str, int] = {}
    for seed in range(31000, 39192):
        obs, counts = episode(seed)
        old, new = gains(obs, delta)
        old_losses.append(old)
        new_losses.append(new)
        for key, value in counts.items():
            incidents[key] = incidents.get(key, 0) + value
    paired = [a - b for a, b in zip(old_losses, new_losses, strict=True)]
    old_mean = sum(old_losses) / len(old_losses)
    new_mean = sum(new_losses) / len(new_losses)
    gain_mean = sum(paired) / len(paired)
    gain_variance = sum((value - gain_mean) ** 2 for value in paired) / (len(paired) - 1)
    lcb = bound(paired, width)
    relative = (old_mean - new_mean) / old_mean if old_mean else 0.0
    return {
        "train_n": len(train),
        "test_n": len(paired),
        "delta": delta,
        "width": width,
        "old_mse": old_mean,
        "new_mse": new_mean,
        "relative_gain": relative,
        "mean_gain": gain_mean,
        "gain_variance": gain_variance,
        "lcb": lcb,
        "identity_lcb": bound([0.0] * len(paired), 0.0),
        "reverse_lcb": bound([-x for x in paired], width),
        "gate": relative >= 0.05 and lcb > 0,
        "train_incidents": train_incidents,
        "test_incidents": incidents,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "report.json").write_text(
        json.dumps(run(), indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
