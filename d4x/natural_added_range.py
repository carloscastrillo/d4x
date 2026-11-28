"""Evaluate a frozen added-range selector on natural simulator resets."""

import argparse
import hashlib
import math
import platform
from pathlib import Path
from typing import Any

from d4x.experiment import write_json
from d4x.sim import Config, GroundEnv
from d4x.vision import ANGLES

OFFSET = math.pi / 32
TOL = 0.05
NAMES = ("compact9", "compact10", "full17")


def select(angles: tuple[float, ...], values: tuple[float, ...]) -> str:
    def interp(yaw: float) -> float:
        for i in range(len(angles) - 1):
            if angles[i] <= yaw <= angles[i + 1]:
                t = (yaw - angles[i]) / (angles[i + 1] - angles[i])
                return values[i] * (1 - t) + values[i + 1] * t
        raise ValueError("Yaw outside profile")

    difference = interp(-OFFSET) - interp(OFFSET)
    return (
        "negative"
        if difference > TOL and not math.isclose(difference, TOL, abs_tol=1e-12)
        else "positive"
    )


def run(output: Path) -> dict[str, Any]:
    config = Config(max_steps=1)
    c = OFFSET / (2 * config.wheel_speed_m_s * config.dt_s / config.wheel_base_m)
    angles = {
        "compact9": ANGLES[::2],
        "compact10": tuple(sorted((*ANGLES[::2], OFFSET))),
        "full17": ANGLES,
    }
    rows: list[dict[str, Any]] = []
    # Freeze all choices and pair eligibility before stepping either action.
    for seed in range(29000, 29240):
        env = GroundEnv(config)
        env.reset(seed=seed)
        profiles = {name: tuple(env.range_at(a) for a in aa) for name, aa in angles.items()}
        rows.append(
            {
                "seed": seed,
                "profiles_m": profiles,
                "choices": {name: select(angles[name], profiles[name]) for name in NAMES},
            }
        )
    pairs = [
        {
            "seeds": [a["seed"], b["seed"]],
            "eligible": max(
                abs(x - y)
                for x, y in zip(
                    a["profiles_m"]["compact9"], b["profiles_m"]["compact9"], strict=True
                )
            )
            <= TOL,
        }
        for a, b in zip(rows[::2], rows[1::2], strict=True)
    ]
    for row in rows:
        candidates = {}
        for name, action in (("positive", (-c, c)), ("negative", (c, -c))):
            env = GroundEnv(config)
            env.reset(seed=row["seed"])
            step = env.step(action)
            candidates[name] = {
                "range_m": step.observation.ranges_m[1],
                "safety": step.safety,
                "collision": step.collision,
                "executed": step.executed,
                "distance_m": step.distance_m,
            }
        row["candidates"] = candidates
    summary = {}
    for name in NAMES:
        selected = [r["candidates"][r["choices"][name]] for r in rows]
        base = [r["candidates"][r["choices"]["compact9"]] for r in rows]
        diff = [s["range_m"] - b["range_m"] for s, b in zip(selected, base, strict=True)]
        decisive = [
            r
            for r in rows
            if abs(r["candidates"]["positive"]["range_m"] - r["candidates"]["negative"]["range_m"])
            > TOL
        ]
        summary[name] = {
            "ray_count": len(angles[name]),
            "mean_range_m": math.fsum(s["range_m"] for s in selected) / len(rows),
            "mean_gain_vs_compact9_m": math.fsum(diff) / len(rows),
            "wins": sum(d > TOL for d in diff),
            "losses": sum(d < -TOL for d in diff),
            "ties": sum(abs(d) <= TOL for d in diff),
            "selected_incidents": sum(
                s["collision"] or s["safety"] != "accepted" for s in selected
            ),
            "selected_contacts": sum(s["collision"] for s in selected),
            "selected_nonaccepted": sum(s["safety"] != "accepted" for s in selected),
            "mean_oracle_regret_m": math.fsum(
                max(v["range_m"] for v in r["candidates"].values()) - s["range_m"]
                for r, s in zip(rows, selected, strict=True)
            )
            / len(rows),
            "correct_decisive": sum(
                r["choices"][name]
                == max(r["candidates"], key=lambda k: r["candidates"][k]["range_m"])
                for r in decisive
            ),
            "decisive_oracle_scenes": len(decisive),
        }
    distinct = separated = 0
    for pair, a, b in zip(pairs, rows[::2], rows[1::2], strict=True):
        worlds = (a, b)
        valid = all(
            all(v["safety"] == "accepted" and not v["collision"] for v in r["candidates"].values())
            and abs(r["candidates"]["positive"]["range_m"] - r["candidates"]["negative"]["range_m"])
            > TOL
            for r in worlds
        )
        oracle = [max(r["candidates"], key=lambda k: r["candidates"][k]["range_m"]) for r in worlds]
        pair["distinct_oracle"] = bool(pair["eligible"] and valid and oracle[0] != oracle[1])
        pair["added_difference_m"] = abs(
            a["profiles_m"]["compact10"][5] - b["profiles_m"]["compact10"][5]
        )
        distinct += pair["distinct_oracle"]
        separated += pair["distinct_oracle"] and pair["added_difference_m"] > TOL
    s = summary["compact10"]
    report = {
        "scenes": len(rows),
        "profiles": summary,
        "gate_passed": s["mean_gain_vs_compact9_m"] >= 0.01
        and s["wins"] + s["losses"] >= 10
        and s["wins"] >= 2 * s["losses"]
        and s["selected_incidents"] <= summary["compact9"]["selected_incidents"],
        "alias": {
            "pairs": len(pairs),
            "eligible": sum(p["eligible"] for p in pairs),
            "distinct_oracle": distinct,
            "added_separated": separated,
        },
    }
    output.mkdir(parents=True, exist_ok=False)
    write_json(output / "scenes.json", rows)
    write_json(output / "pairs.json", pairs)
    write_json(output / "report.json", report)

    def digest(p: Path) -> str:
        return hashlib.sha256(p.read_bytes()).hexdigest()

    write_json(
        output / "manifest.json",
        {
            "python": platform.python_version(),
            "protocol_sha256": digest(Path("docs/adr/0033-natural-added-range.md")),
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
