"""Collect scene-disjoint transitions and verify their provenance offline."""

import argparse
import hashlib
import json
import math
import tomllib
from dataclasses import asdict
from pathlib import Path
from typing import Any

from d4x.experiment import run, validate_seeds, write_json
from d4x.sim import Config, GroundEnv

SPLITS = ("train", "validation", "test")
OBSERVATION_KEYS = {"time_s", "ranges_m", "energy_fraction"}


def content_fingerprint(directory: Path) -> str:
    """Identify config and learner records independently of collector provenance."""
    names = ("dataset.toml", "train.jsonl", "validation.jsonl", "test.jsonl")
    hashes = {name: hashlib.sha256((directory / name).read_bytes()).hexdigest() for name in names}
    canonical = json.dumps(hashes, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def validate_splits(value: Any) -> dict[str, list[int]]:
    if not isinstance(value, dict) or set(value) != set(SPLITS):
        raise ValueError("Expected train, validation and test scene seed lists")
    seen: set[int] = set()
    result: dict[str, list[int]] = {}
    for name in SPLITS:
        seeds = validate_seeds(value[name])
        if seen.intersection(seeds):
            raise ValueError("Scene seeds must be disjoint across splits")
        seen.update(seeds)
        result[name] = seeds
    return result


def strict_json(text: str) -> Any:
    def pairs(items: list[tuple[str, Any]]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, value in items:
            if key in result:
                raise ValueError(f"Duplicate JSON key: {key}")
            result[key] = value
        return result

    def number(value: str) -> float:
        parsed = float(value)
        if not math.isfinite(parsed):
            raise ValueError("Nonfinite JSON value")
        return parsed

    return json.loads(text, object_pairs_hook=pairs, parse_float=number, parse_constant=number)


def build(config_path: Path, output: Path) -> dict[str, Any]:
    """Collect two controls per scene and separate learner features from audit truth."""
    document = tomllib.loads(config_path.read_text(encoding="utf-8"))
    if set(document) != {"splits", "environment"}:
        raise ValueError("Expected exactly splits and environment")
    splits = validate_splits(document["splits"])
    config = Config(**document["environment"])
    output.mkdir(parents=True, exist_ok=False)
    manifest: dict[str, Any] = {"schema_version": 1, "splits": splits, "scenes": {}, "counts": {}}
    all_scenes: set[str] = set()
    for split in SPLITS:
        seeds = splits[split]
        protocol = (
            f"seeds = {json.dumps(seeds)}\n\n[environment]\n"
            + "\n".join(f"{key} = {json.dumps(value)}" for key, value in asdict(config).items())
            + "\n"
        )
        protocol_path = output / f"{split}.toml"
        protocol_path.write_text(protocol, encoding="utf-8", newline="\n")
        run(protocol_path, output / split)
        scene_ids: dict[str, str] = {}
        count = 0
        with (output / f"{split}.jsonl").open("w", encoding="utf-8", newline="\n") as data:
            for seed in seeds:
                env = GroundEnv(config)
                env.reset(seed=seed)
                geometry = {
                    "arena_m": config.arena_m,
                    "radius_m": config.radius_m,
                    "initial_pose": [env.x, env.y, env.theta],
                    "obstacles": [asdict(o) for o in env.obstacles],
                }
                scene_id = hashlib.sha256(json.dumps(geometry, sort_keys=True).encode()).hexdigest()
                if scene_id in all_scenes:
                    raise ValueError("Duplicate generated scene, even with distinct seeds")
                all_scenes.add(scene_id)
                scene_ids[str(seed)] = scene_id
                for policy in ("random", "heuristic"):
                    with (output / split / f"{policy}-{seed}.jsonl").open(encoding="utf-8") as raw:
                        for index, line in enumerate(raw, 1):
                            record = strict_json(line)
                            result = record["result"]
                            transition = {
                                "schema_version": 1,
                                "split": split,
                                "scene_id": scene_id,
                                "episode_id": f"{policy}:{seed}",
                                "step": index,
                                "observation": record["observation"],
                                "action_proposed": result["proposed"],
                                "action_executed": result["executed"],
                                "next_observation": result["observation"],
                                "terminated": result["terminated"],
                                "truncated": result["truncated"],
                                "safety": result["safety"],
                                "collision": result["collision"],
                                "energy_used_j": result["energy_used_j"],
                            }
                            data.write(
                                json.dumps(transition, sort_keys=True, allow_nan=False) + "\n"
                            )
                            count += 1
        manifest["scenes"][split] = scene_ids
        manifest["counts"][split] = {"episodes": len(seeds) * 2, "transitions": count}
    # Copy the input bytes; provenance should remain interpretable after the source path moves.
    (output / "dataset.toml").write_bytes(config_path.read_bytes())
    manifest["files"] = {
        p.relative_to(output).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(output.rglob("*"))
        if p.is_file()
    }
    write_json(output / "dataset-manifest.json", manifest)
    return verify(output)


def verify(directory: Path) -> dict[str, Any]:
    """Verify checksums, scene separation and transition lifecycle before dataset use."""
    manifest: dict[str, Any] = strict_json(
        (directory / "dataset-manifest.json").read_text(encoding="utf-8")
    )
    if manifest["schema_version"] != 1:
        raise ValueError("Unsupported dataset schema version")
    splits = validate_splits(manifest["splits"])
    root = directory.resolve()
    for name, digest in manifest["files"].items():
        path = (directory / name).resolve()
        if not path.is_relative_to(root):
            raise ValueError("Artifact path escapes dataset directory")
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f"Checksum mismatch: {name}")
    all_scenes: set[str] = set()
    for split in SPLITS:
        scene_ids = manifest["scenes"][split]
        if set(scene_ids) != {str(seed) for seed in splits[split]}:
            raise ValueError("Scene IDs do not match configured seeds")
        scenes = set(scene_ids.values())
        if len(scenes) != len(splits[split]) or scenes.intersection(all_scenes):
            raise ValueError("Scene identities overlap")
        all_scenes.update(scenes)
        expected_episodes = {
            f"{policy}:{seed}": scene_ids[str(seed)]
            for seed in splits[split]
            for policy in ("random", "heuristic")
        }
        if f"{split}.jsonl" not in manifest["files"]:
            raise ValueError("Transition file is missing from checksum manifest")
        last: dict[str, tuple[int, dict[str, Any], bool]] = {}
        count = 0
        with (directory / f"{split}.jsonl").open(encoding="utf-8") as handle:
            for line in handle:
                row = strict_json(line)
                if (
                    row["schema_version"] != 1
                    or row["split"] != split
                    or row["scene_id"] not in scenes
                    or expected_episodes.get(row["episode_id"]) != row["scene_id"]
                ):
                    raise ValueError("Transition provenance mismatch")
                if (
                    set(row["observation"]) != OBSERVATION_KEYS
                    or set(row["next_observation"]) != OBSERVATION_KEYS
                ):
                    raise ValueError("Learner observations contain unexpected fields")
                previous = last.get(row["episode_id"])
                if previous is None:
                    if row["step"] != 1:
                        raise ValueError("Episode must begin at step 1")
                elif (
                    previous[2]
                    or row["step"] != previous[0] + 1
                    or row["observation"] != previous[1]
                ):
                    raise ValueError("Broken transition chain or step after episode end")
                last[row["episode_id"]] = (
                    row["step"],
                    row["next_observation"],
                    row["terminated"] or row["truncated"],
                )
                count += 1
        expected = manifest["counts"][split]
        if (
            count != expected["transitions"]
            or len(last) != expected["episodes"]
            or set(last) != set(expected_episodes)
            or not all(v[2] for v in last.values())
        ):
            raise ValueError("Episode counts or terminal records do not match manifest")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    collect = commands.add_parser("build")
    collect.add_argument("--config", type=Path, default=Path("experiments/dataset.toml"))
    collect.add_argument("--output", type=Path, required=True)
    check = commands.add_parser("verify")
    check.add_argument("directory", type=Path)
    args = parser.parse_args()
    manifest = (
        build(args.config, args.output) if args.command == "build" else verify(args.directory)
    )
    print(
        json.dumps(
            {"schema_version": manifest["schema_version"], "counts": manifest["counts"]}, indent=2
        )
    )


if __name__ == "__main__":
    main()
