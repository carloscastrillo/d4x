"""Frozen state-conditioned episode experiment (ADR 0038)."""

import argparse
import hashlib
import json
import math
import platform
from pathlib import Path

from d4x.episode_progress import H, episode, fit, gains


def bin_index(value: float) -> int:
    return min(int(value * 3), 2)


def fit_bins(
    episodes: list[list[tuple[float, ...]]], pooled: list[list[float]]
) -> tuple[list[list[list[float]]], list[list[list[int]]]]:
    corrections, counts = [], []
    for t in range(H):
        rows, count_rows = [], []
        for c in range(3):
            groups: list[list[float]] = [[], [], []]
            for obs in episodes:
                groups[bin_index(obs[t][c])].append(obs[t + 1][c] - obs[t][c])
            rows.append(
                [sum(group) / len(group) if len(group) >= 20 else pooled[t][c] for group in groups]
            )
            count_rows.append([len(group) for group in groups])
        corrections.append(rows)
        counts.append(count_rows)
    return corrections, counts


def conditioned_loss(obs: list[tuple[float, ...]], delta: list[list[list[float]]]) -> float:
    return sum(
        (max(0.0, min(1.0, obs[t][c] + delta[t][c][bin_index(obs[t][c])])) - obs[t + 1][c]) ** 2
        / (3 * H)
        for t in range(H)
        for c in range(3)
    )


def contrast(values: list[float], width: float) -> dict[str, float]:
    n = len(values)
    mean = sum(values) / n
    variance = sum((x - mean) ** 2 for x in values) / (n - 1)
    log = math.log(2 / 0.025)
    lower = (
        mean
        if width == 0
        else mean - math.sqrt(2 * variance * log / n) - 7 * width * log / (3 * (n - 1))
    )
    return {"mean": mean, "variance": variance, "width": width, "lower_bound": lower}


def run() -> dict[str, object]:
    train_runs = [episode(seed) for seed in range(40100, 40356)]
    train = [obs for obs, _ in train_runs]
    pooled = fit(train)
    delta, counts = fit_bins(train, pooled)
    widths = [
        4
        / (3 * H)
        * sum(
            max(abs(delta[t][c][b] - (pooled[t][c] if against_pooled else 0)) for b in range(3))
            for t in range(H)
            for c in range(3)
        )
        for against_pooled in (False, True)
    ]
    incidents: dict[str, dict[str, int]] = {"train": {}, "test": {}}
    for _, events in train_runs:
        for key, value in events.items():
            incidents["train"][key] = incidents["train"].get(key, 0) + value
    losses: list[list[float]] = [[], [], []]
    for seed in range(41000, 49192):
        obs, events = episode(seed)
        old, pooled_loss = gains(obs, pooled)
        for row, loss in zip(losses, (old, pooled_loss, conditioned_loss(obs, delta)), strict=True):
            row.append(loss)
        for key, value in events.items():
            incidents["test"][key] = incidents["test"].get(key, 0) + value
    means = [sum(row) / len(row) for row in losses]
    comparisons = [
        contrast([a - b for a, b in zip(row, losses[2], strict=True)], width)
        for row, width in zip(losses[:2], widths, strict=True)
    ]
    relative = (means[0] - means[2]) / means[0]
    return {
        "train_n": len(train),
        "test_n": len(losses[0]),
        "pooled": pooled,
        "conditioned": delta,
        "bin_counts": counts,
        "mse": dict(zip(("persistence", "pooled", "conditioned"), means, strict=True)),
        "relative_gain_vs_persistence": relative,
        "relative_gain_vs_pooled": (means[1] - means[2]) / means[1],
        "vs_persistence": comparisons[0],
        "vs_pooled": comparisons[1],
        "gate": relative >= 0.05 and all(c["lower_bound"] > 0 for c in comparisons),
        "incidents": incidents,
    }


def main(output: Path) -> None:
    output.mkdir(parents=True, exist_ok=True)
    report = json.dumps(run(), indent=2, sort_keys=True) + "\n"
    (output / "report.json").write_text(report, encoding="utf-8", newline="\n")
    paths = [
        *sorted(Path("d4x").glob("*.py")),
        Path("uv.lock"),
        Path("pyproject.toml"),
        Path("docs/adr/0037-dynamic-episode-progress.md"),
        Path("docs/adr/0038-state-conditioned-progress.md"),
    ]
    hashes = {str(p).replace("\\", "/"): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    manifest = {
        "version": 1,
        "python": platform.python_version(),
        "preregistration_commit": "516f60a",
        "sha256": hashes,
        "report_sha256": hashlib.sha256(report.encode()).hexdigest(),
    }
    (output / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    main(parser.parse_args().output)
