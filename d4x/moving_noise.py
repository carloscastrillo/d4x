"""Preregistered moving trajectories with a manufactured noise-only control."""

import argparse
import hashlib
import json
import platform
import random
from pathlib import Path
from typing import Any

from d4x.episode_progress import COMMANDS, H, fit
from d4x.sim import Config, GroundEnv
from d4x.state_conditioned_progress import bin_index, fit_bins


def rng_for(seed: int, domain: str) -> random.Random:
    key = hashlib.sha256(f"d4x-moving-noise-v1:{seed}:{domain}".encode()).digest()
    return random.Random(int.from_bytes(key, "big"))


def reading(center: tuple[float, ...], rng: random.Random) -> tuple[float, ...]:
    return tuple((x + rng.uniform(-min(0.06, x, 2 - x), min(0.06, x, 2 - x))) / 2 for x in center)


def trajectory(seed: int) -> dict[str, Any]:
    rng = rng_for(seed, "trajectory")
    env = GroundEnv(Config(max_steps=H))
    clean = [env.reset(seed=seed).ranges_m]
    obs = [reading(clean[0], rng)]
    steps = []
    for t, action in enumerate(COMMANDS):
        step = env.step(action)
        if step.terminated or (step.truncated and t != H - 1):
            raise RuntimeError("early simulator exhaustion")
        clean.append(step.observation.ranges_m)
        obs.append(reading(clean[-1], rng))
        steps.append(
            {
                "proposed": action,
                "executed": step.executed,
                "safety": step.safety,
                "collision": step.collision,
                "terminated": step.terminated,
                "truncated": step.truncated,
                "reason": step.reason,
            }
        )
    return {"seed": seed, "clean_m": clean, "observations": obs, "steps": steps}


def compare(old: float, new: float, target: float) -> float:
    return (old - target) ** 2 - (new - target) ** 2


def screen(record: dict[str, Any], correction: list[list[list[float]]]) -> dict[str, Any]:
    obs, clean = record["observations"], record["clean_m"]
    rng = rng_for(record["seed"], "noise-only")
    values = []
    for t in range(H):
        for c in range(3):
            x = obs[t][c]
            raw = x + correction[t][c][bin_index(x)]
            q = max(0.0, min(1.0, raw))
            p = min(1.0, q + 0.06)
            d = min(0.06, q, 1 - q)
            null_target = reading((2 * q,), rng)[0]
            target = obs[t + 1][c]
            truth = clean[t + 1][c] / 2
            values.append(
                {
                    "q": q,
                    "p": p,
                    "d": d,
                    "raw_q": raw,
                    "target": target,
                    "null_target": null_target,
                    "gain": compare(p, q, target),
                    "clean_gain": compare(p, q, truth),
                    "null_gain": compare(q - d, q + d, null_target),
                    "identity_gain": compare(q, q, target),
                }
            )

    def mean(name: str) -> float:
        return float(sum(v[name] for v in values) / len(values))

    return {
        "seed": record["seed"],
        "values": values,
        "gain": mean("gain"),
        "clean_gain": mean("clean_gain"),
        "null_gain": mean("null_gain"),
        "identity_gain": mean("identity_gain"),
        "null_energy": sum(v["d"] ** 2 for v in values),
    }


def run(output: Path) -> None:
    output.mkdir(parents=True, exist_ok=False)
    train = [trajectory(i) for i in range(63000, 63025)]
    test = [trajectory(i) for i in range(63025, 63050)]
    episodes = [r["observations"] for r in train]
    pooled = fit(episodes)
    correction, counts = fit_bins(episodes, pooled)
    screens = [screen(r, correction) for r in test]
    threshold = 0.0005
    positive = sum(s["gain"] > threshold for s in screens)
    clean_positive = sum(s["clean_gain"] > 0 for s in screens)
    false_alarm = sum(s["null_gain"] > threshold for s in screens)
    identity = sum(s["identity_gain"] > threshold for s in screens)
    energy = sum(s["null_energy"] > 0 for s in screens)
    report = {
        "positive": positive,
        "clean_positive": clean_positive,
        "noise_false_alarms": false_alarm,
        "identity_positive": identity,
        "nondegenerate_scenes": energy,
        "mean_gain": sum(s["gain"] for s in screens) / 25,
        "mean_clean_gain": sum(s["clean_gain"] for s in screens) / 25,
        "mean_null_gain": sum(s["null_gain"] for s in screens) / 25,
        "prediction_clips": sum(
            v["raw_q"] < 0 or v["raw_q"] > 1 for s in screens for v in s["values"]
        ),
        "zero_amplitude_readings": sum(
            x in (0, 2) for r in train + test for row in r["clean_m"] for x in row
        ),
        "incidents": {
            k: sum(bool(step[k]) for r in train + test for step in r["steps"])
            for k in ("collision", "terminated", "truncated")
        },
        "gate": positive >= 20
        and clean_positive >= 20
        and false_alarm <= 5
        and identity == 0
        and energy >= 20,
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
        Path("d4x/moving_noise.py"),
        Path("d4x/episode_progress.py"),
        Path("d4x/state_conditioned_progress.py"),
        Path("d4x/sim.py"),
        Path("docs/adr/0043-moving-noise-discrimination.md"),
        Path("uv.lock"),
        Path("pyproject.toml"),
    ]
    hashes = {
        p.as_posix(): hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
        for p in paths
    }
    write(
        "manifest.json",
        {
            "python": platform.python_version(),
            "preregistration": "8d83020f436ebd7ac731b5feaed7c1f2e9c2bcbc",
            "source_sha256_lf": hashes,
            "artifacts": {
                p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(output.iterdir())
            },
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    run(parser.parse_args().output)
