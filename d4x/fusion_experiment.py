"""Replay actual planar sensor packets with frozen delivery and dropout faults."""

import argparse
import hashlib
import platform
import random
import tomllib
from collections import Counter
from dataclasses import asdict, replace
from itertools import groupby
from pathlib import Path
from typing import Any, TextIO

from d4x.dataset import strict_json
from d4x.experiment import write_json
from d4x.fusion import Synchronizer
from d4x.imu import Reading, episode, fit_bias
from d4x.imu import read_protocol as read_imu_protocol
from d4x.observations import Channel, Frame, nonnegative_integer
from d4x.reaching import log_row
from d4x.sim import Config

NAMES = ("ranges", "energy", "gyro", "accel", "relative_yaw")


def read_protocol(path: Path) -> dict[str, Any]:
    protocol = tomllib.loads(path.read_text(encoding="utf-8"))
    if set(protocol) != {
        "schema_version",
        "scenes",
        "noise_seed",
        "steps",
        "tick_offset_ns",
        "imu_protocol_sha256",
        "gyro_outage_start",
        "gyro_outage_stop",
        "accel_missing_step",
        "ranges_partial_step",
        "late_range_step",
        "late_range_delay_ns",
        "period_steps",
        "latency_ns",
        "max_age_ns",
    }:
        raise ValueError("Unexpected fusion protocol fields")
    if type(protocol["schema_version"]) is not int or protocol["schema_version"] != 1:
        raise ValueError("Unsupported fusion protocol version")
    scenes = protocol["scenes"]
    if not isinstance(scenes, list) or not scenes:
        raise ValueError("Need a nonempty list of simulator scene seeds")
    for scene in scenes:
        nonnegative_integer(scene, "Scene seed")
    if len(set(scenes)) != len(scenes):
        raise ValueError("Simulator scene seeds must be distinct")
    if set(scenes).intersection(range(100, 105)):
        raise ValueError("Do not spend the original reserved scenes")
    for key in (
        "noise_seed",
        "steps",
        "tick_offset_ns",
        "gyro_outage_start",
        "gyro_outage_stop",
        "accel_missing_step",
        "ranges_partial_step",
        "late_range_step",
        "late_range_delay_ns",
    ):
        nonnegative_integer(protocol[key], key)
    for key in ("period_steps", "latency_ns", "max_age_ns"):
        if not isinstance(protocol[key], dict) or set(protocol[key]) != set(NAMES):
            raise ValueError("Timing tables must name exactly the five source channels")
        for value in protocol[key].values():
            nonnegative_integer(value, key)
            if key == "period_steps" and value == 0:
                raise ValueError("Channel periods must be positive")
    if not 1 <= protocol["gyro_outage_start"] < protocol["gyro_outage_stop"] <= protocol["steps"]:
        raise ValueError("Outage must have a recovery step inside the episode")
    for key, channel in (
        ("accel_missing_step", "accel"),
        ("ranges_partial_step", "ranges"),
        ("late_range_step", "ranges"),
    ):
        if not 1 <= protocol[key] <= protocol["steps"] or (
            protocol[key] % protocol["period_steps"][channel]
        ):
            raise ValueError("Fault must coincide with a captured channel inside the episode")
    if (
        not max(protocol["latency_ns"].values())
        <= protocol["tick_offset_ns"]
        < round(Config().dt_s * 1e9)
        or protocol["late_range_delay_ns"] <= protocol["latency_ns"]["ranges"]
    ):
        raise ValueError("Need bounded normal latency and an explicitly later range delivery")
    return protocol


def deliveries(frames: list[Frame], protocol: dict[str, Any]) -> list[Frame]:
    scheduled: list[tuple[int, Channel]] = []
    for frame in frames:
        for channel in frame.channels:
            name, step = channel.name, frame.sequence
            if step % protocol["period_steps"][name] or (
                name == "gyro"
                and protocol["gyro_outage_start"] <= step < protocol["gyro_outage_stop"]
            ):
                continue
            if name == "accel" and step == protocol["accel_missing_step"]:
                channel = replace(channel, values=(None,) * len(channel.values))
            if name == "ranges" and step == protocol["ranges_partial_step"]:
                channel = replace(channel, values=(channel.values[0], None, channel.values[2]))
            delay = protocol["latency_ns"][name]
            if name == "ranges" and step == protocol["late_range_step"]:
                delay = protocol["late_range_delay_ns"]
            scheduled.append((channel.time_ns + delay, channel))
    scheduled.sort(key=lambda item: (item[0], item[1].name, item[1].time_ns))
    return [
        Frame(frames[0].episode_id, sequence, arrival, (channel,))
        for sequence, (arrival, channel) in enumerate(scheduled)
    ]


def replay(
    frames: list[Frame], protocol: dict[str, Any], delivery_log: TextIO, aligned_log: TextIO
) -> dict[str, Any]:
    templates, budgets = frames[0].channels, protocol["max_age_ns"]
    synchronizer = Synchronizer(frames[0].episode_id, templates, budgets)
    events = deliveries(frames, protocol)
    baseline: dict[str, Channel] = {}
    status = {name: Counter[str]() for name in NAMES}
    stale_valid = dict.fromkeys(NAMES, 0)
    ignored = dict.fromkeys(NAMES, 0)
    maximum_valid_age = dict.fromkeys(NAMES, 0)
    previous_valid_capture: dict[str, int] = {}
    index = violations = baseline_regressions = aligned_regressions = peak = maximum_skew = 0
    recovery = None
    for source in frames:
        tick = source.time_ns + protocol["tick_offset_ns"]
        while index < len(events) and events[index].time_ns <= tick:
            event = events[index]
            old = synchronizer.push(event)
            for name in old:
                ignored[name] += 1
            channel = event.channels[0]
            prior = baseline.get(channel.name)
            regressed = prior is not None and channel.time_ns < prior.time_ns
            baseline_regressions += regressed
            baseline[channel.name] = channel
            peak = max(peak, synchronizer.buffered_channels)
            log_row(
                delivery_log,
                {"packet": event.to_dict(), "ignored_older": old, "baseline_regressed": regressed},
            )
            index += 1
        aligned = synchronizer.sample(tick)
        baseline_ages = {}
        for channel, age in zip(aligned.frame.channels, aligned.ages, strict=True):
            name = channel.name
            status[name][age.state] += 1
            if any(channel.valid):
                if age.age_ns is None or not 0 <= age.age_ns <= budgets[name]:
                    violations += 1
                else:
                    maximum_valid_age[name] = max(maximum_valid_age[name], age.age_ns)
                if channel.time_ns < previous_valid_capture.get(name, 0):
                    aligned_regressions += 1
                previous_valid_capture[name] = channel.time_ns
            if age.state in ("unseen", "missing", "stale") and any(channel.valid):
                violations += 1
            held = baseline.get(name)
            baseline_ages[name] = None if held is None else tick - held.time_ns
            if held is not None and any(held.valid) and tick - held.time_ns > budgets[name]:
                stale_valid[name] += 1
            if (
                name == "gyro"
                and source.sequence >= protocol["gyro_outage_stop"]
                and age.state == "fresh"
                and recovery is None
            ):
                recovery = source.sequence
        maximum_skew = max(maximum_skew, aligned.capture_skew_ns or 0)
        baseline_packet = Frame(
            source.episode_id,
            aligned.frame.sequence,
            tick,
            tuple(
                baseline.get(c.name)
                or replace(c, time_ns=0, values=(None,) * len(c.values), confidence=None)
                for c in templates
            ),
        )
        log_row(
            aligned_log,
            {
                **aligned.to_dict(),
                "baseline_packet": baseline_packet.to_dict(),
                "baseline_ages_ns": baseline_ages,
            },
        )
    if index != len(events):
        raise ValueError("Delivery schedule extends past the final fusion tick")
    return {
        "episode": frames[0].episode_id,
        "ticks": len(frames),
        "input_packets": len(events),
        "status_counts": {name: dict(counts) for name, counts in status.items()},
        "ignored_older": ignored,
        "baseline_stale_valid": stale_valid,
        "baseline_capture_regressions": baseline_regressions,
        "aligned_capture_regressions": aligned_regressions,
        "freshness_or_mask_violations": violations,
        "maximum_valid_age_ns": maximum_valid_age,
        "maximum_capture_skew_ns": maximum_skew,
        "maximum_buffered_channels": peak,
        "gyro_first_recovery_step": recovery,
        "gate_passed": violations == aligned_regressions == 0
        and peak <= len(templates)
        and ignored["ranges"] == 1
        and baseline_regressions > 0
        and sum(stale_valid.values()) > 0
        and status["gyro"]["stale"] > 0
        and recovery == protocol["gyro_outage_stop"]
        and status["ranges"]["partial"] > 0
        and status["accel"]["missing"] > 0
        and sum(counts["unseen"] for counts in status.values()) > 0,
    }


def run(protocol_path: Path, imu_path: Path, output: Path) -> dict[str, Any]:
    protocol = read_protocol(protocol_path)
    if hashlib.sha256(imu_path.read_bytes()).hexdigest() != protocol["imu_protocol_sha256"]:
        raise ValueError("IMU protocol differs from the frozen source pin")
    imu_protocol, noise = read_imu_protocol(imu_path)
    if protocol["noise_seed"] not in imu_protocol["noise_seeds"]:
        raise ValueError("Noise seed is outside the pinned source profile")
    config = Config(max_steps=protocol["steps"])
    output.mkdir(parents=True, exist_ok=False)
    rng = random.Random(f"d4x-imu-calibration-v1:{protocol['noise_seed']}")
    samples = [
        Reading(
            round(index * config.dt_s * 1e9),
            *noise.measure((0, 0, 0), (0, 0, noise.gravity_m_s2), rng),
        )
        for index in range(imu_protocol["calibration_samples"])
    ]
    fit = fit_bias(samples, noise.gravity_m_s2)
    write_json(
        output / "calibration.json",
        {"fit": asdict(fit), "samples": [asdict(sample) for sample in samples]},
    )
    with (output / "source.jsonl").open("w", encoding="utf-8", newline="\n") as handle:
        for scene in protocol["scenes"]:
            for policy in ("random", "heuristic"):
                episode(config, noise, fit, protocol["noise_seed"], scene, policy, handle)
    results = []
    with (
        (output / "source.jsonl").open(encoding="utf-8") as source,
        (output / "deliveries.jsonl").open("w", encoding="utf-8", newline="\n") as delivery_log,
        (output / "aligned.jsonl").open("w", encoding="utf-8", newline="\n") as aligned_log,
    ):
        records = (strict_json(line) for line in source)
        for _, group in groupby(records, key=lambda row: row["packet"]["episode_id"]):
            frames = [Frame.from_dict(row["packet"]) for row in group]
            if len(frames) != protocol["steps"]:
                raise ValueError("Source episode ended before the frozen fault timeline")
            results.append(replay(frames, protocol, delivery_log, aligned_log))
    report = {
        "episodes": results,
        "gate_passed": all(result["gate_passed"] for result in results),
        "simulated_delays_only": True,
        "clock_drift_estimated": False,
        "learning_benefit_evaluated": False,
        "physical_safety_validated": False,
    }
    write_json(output / "report.json", report)
    hashes = {}
    for path in sorted(output.iterdir()):
        with path.open("rb") as handle:
            hashes[path.name] = hashlib.file_digest(handle, "sha256").hexdigest()
    write_json(
        output / "manifest.json",
        {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "protocol": protocol,
            "environment": asdict(config),
            "protocol_sha256": hashlib.sha256(protocol_path.read_bytes()).hexdigest(),
            "imu_protocol_sha256": hashlib.sha256(imu_path.read_bytes()).hexdigest(),
            "lock_sha256": hashlib.sha256(Path("uv.lock").read_bytes()).hexdigest(),
            "source_sha256": {
                path.name: hashlib.sha256(path.read_bytes()).hexdigest()
                for path in sorted(Path(__file__).parent.glob("*.py"))
            },
            "artifacts_sha256": hashes,
        },
    )
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("experiments/fusion.toml"))
    parser.add_argument("--imu", type=Path, default=Path("experiments/imu.toml"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(run(args.config, args.imu, args.output))


if __name__ == "__main__":
    main()
