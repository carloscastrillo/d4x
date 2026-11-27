"""Certify paired predictive improvement on independent bounded measurements."""

import argparse
import hashlib
import math
import platform
import tomllib
from pathlib import Path
from typing import Any

import numpy as np

from d4x.aliasing import Vector, make_case, population, read_protocol, risk
from d4x.experiment import validate_seeds, write_json
from d4x.memory import checked
from d4x.sim import Config


def certify(
    old: Vector, new: Vector, targets: tuple[Vector, ...], sensor_range: float, delta: float
) -> dict[str, float | int]:
    """Bound normalized MSE gain; require frozen predictions and independent iid targets."""
    try:
        valid_range = (
            type(sensor_range) in (int, float) and math.isfinite(sensor_range) and sensor_range > 0
        )
    except OverflowError:
        valid_range = False
    if not valid_range or type(delta) not in (int, float) or not 0 < delta < 1 or not targets:
        raise ValueError("Need positive finite range, nonempty targets and delta in (0,1)")
    prior = checked(old, (3,), (0, sensor_range)) / sensor_range
    fitted = checked(new, (3,), (0, sensor_range)) / sensor_range
    measured = checked(targets, (len(targets), 3), (0, sensor_range)) / sensor_range
    gain = float(np.mean((prior - measured) ** 2 - (fitted - measured) ** 2))
    width = float(2 * np.sum(np.abs(prior - fitted)) / 3)
    radius = width * math.sqrt(-math.log(delta) / (2 * len(targets)))
    lower = gain - radius
    return {
        "validation_count": len(targets),
        "empirical_gain": gain,
        "range_width": width,
        "radius": radius,
        "lower_bound": lower,
        "progress_signal": max(0.0, lower),
    }


def sample(outcomes: tuple[Vector, ...], count: int, domain: str) -> tuple[Vector, ...]:
    digest = hashlib.sha256(f"d4x-progress-v1:{domain}".encode()).digest()
    rng = np.random.default_rng(int.from_bytes(digest[:8], "big"))
    return tuple(outcomes[int(i)] for i in rng.integers(0, len(outcomes), count))


def run(protocol_path: Path, aliasing_path: Path, output: Path) -> dict[str, Any]:
    protocol = tomllib.loads(protocol_path.read_text(encoding="utf-8"))
    if (
        set(protocol)
        != {
            "schema_version",
            "seeds",
            "training_counts",
            "validation_count",
            "family_delta",
            "aliasing_protocol_sha256",
        }
        or type(protocol["schema_version"]) is not int
        or protocol["schema_version"] != 1
        or protocol["training_counts"] != [4, 16, 64]
        or type(protocol["validation_count"]) is not int
        or protocol["validation_count"] != 512
        or type(protocol["family_delta"]) not in (int, float)
        or protocol["family_delta"] != 0.05
        or hashlib.sha256(aliasing_path.read_bytes()).hexdigest()
        != protocol["aliasing_protocol_sha256"]
    ):
        raise ValueError("Invalid progress protocol or changed aliasing source")
    seeds = validate_seeds(protocol["seeds"])
    if seeds != [11, 23, 37, 51, 71]:
        raise ValueError("Progress study requires the frozen five seeds")
    aliasing = read_protocol(aliasing_path)
    config = Config(max_steps=1)
    comparisons = (
        len(seeds) * len(aliasing["commands"]) * len(aliasing["noise_amplitudes_m"]) * 3 * 2
    )
    delta = protocol["family_delta"] / comparisons
    output.mkdir(parents=True, exist_ok=False)
    records, samples = [], []
    for index in range(len(aliasing["commands"])):
        pair, metrics = make_case(config, aliasing, index)
        if not metrics["gate_passed"]:
            raise ValueError("Existing counterfactual contract failed")
        first, second = (
            tuple(world["following"]["channels"][0]["values"]) for world in pair["worlds"]
        )
        current: Vector = tuple(pair["worlds"][0]["current"]["channels"][0]["values"])
        for amplitude in aliasing["noise_amplitudes_m"]:
            outcomes = population(first, second, amplitude)
            oracle: Vector = tuple(np.mean(outcomes, axis=0).tolist())
            oracle_risk = risk(oracle, outcomes)
            controls = (
                ("persistence", current, risk(current, outcomes)),
                ("mean_oracle", oracle, oracle_risk),
            )
            for seed in seeds:
                identity = f"{seed}:{index}:{amplitude}"
                training = sample(outcomes, 64, f"train:{identity}")
                predictions = {
                    count: tuple(np.mean(training[:count], axis=0).tolist())
                    for count in protocol["training_counts"]
                }
                validation = sample(
                    outcomes, protocol["validation_count"], f"validation:{identity}"
                )
                samples.append(
                    {
                        "case": index,
                        "amplitude_m": amplitude,
                        "seed": seed,
                        "training_targets": training,
                        "validation_targets": validation,
                    }
                )
                for count, prediction in predictions.items():
                    fitted_risk = risk(prediction, outcomes)
                    for control, old, old_risk in controls:
                        certificate = certify(old, prediction, validation, config.range_m, delta)
                        exact = (old_risk - fitted_risk) / config.range_m**2
                        records.append(
                            {
                                "case": index,
                                "amplitude_m": amplitude,
                                "seed": seed,
                                "training_count": count,
                                "control": control,
                                "old_prediction_m": old,
                                "fitted_prediction_m": prediction,
                                "certificate": certificate,
                                "audit_exact_gain": exact,
                                "audit_residual_floor": oracle_risk / config.range_m**2,
                            }
                        )
    learned = [r for r in records if r["control"] == "persistence" and r["training_count"] == 64]
    certified = sum(r["certificate"]["progress_signal"] > 0 for r in learned)
    false_oracle = sum(
        r["control"] == "mean_oracle" and r["certificate"]["progress_signal"] > 0 for r in records
    )
    violations = sum(
        r["certificate"]["lower_bound"] > r["audit_exact_gain"] + 1e-12 for r in records
    )
    report = {
        "comparisons": comparisons,
        "family_delta": protocol["family_delta"],
        "delta": delta,
        "certified_persistence_at64": certified,
        "persistence_at64": len(learned),
        "false_oracle_certificates": false_oracle,
        "lower_bound_violations": violations,
        "minimum_audit_residual_floor": min(r["audit_residual_floor"] for r in records),
        "gate_passed": violations == 0 and false_oracle == 0 and certified / len(learned) >= 0.8,
        "reused_designed_populations_not_new_scenes": True,
        "reward_policy_evaluated": False,
        "physical_safety_validated": False,
    }
    write_json(output / "samples.json", samples)
    write_json(output / "comparisons.json", records)
    write_json(output / "report.json", report)
    write_json(
        output / "manifest.json",
        {
            "protocol": protocol,
            "python": platform.python_version(),
            "numpy": np.__version__,
            "protocol_sha256": hashlib.sha256(protocol_path.read_bytes()).hexdigest(),
            "aliasing_protocol_sha256": hashlib.sha256(aliasing_path.read_bytes()).hexdigest(),
            "lock_sha256": hashlib.sha256(Path("uv.lock").read_bytes()).hexdigest(),
            "source_sha256": {
                p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                for p in sorted(Path(__file__).parent.glob("*.py"))
            },
            "artifacts_sha256": {
                p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(output.iterdir())
            },
        },
    )
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("experiments/progress.toml"))
    parser.add_argument("--aliasing-config", type=Path, default=Path("experiments/aliasing.toml"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(run(args.config, args.aliasing_config, args.output))


if __name__ == "__main__":
    main()
