"""Seal bounded local telemetry alongside the existing memory checkpoint."""

import hashlib
from collections.abc import Iterable
from io import BytesIO
from pathlib import Path
from typing import Any

from d4x.dataset import strict_json
from d4x.memory import Memory, canonical
from d4x.observations import Frame

MAX_BYTES = 1048576
MAX_RECORDS = 256


def bounded_read(path: Path, limit: int) -> bytes:
    with path.open("rb") as handle:
        raw = handle.read(limit + 1)
    if len(raw) > limit:
        raise ValueError("Storage byte quota exceeded")
    return raw


def encode_frames(frames: Iterable[Frame]) -> tuple[tuple[Frame, ...], bytes]:
    chunk: list[Frame] = []
    encoded = []
    size = 0
    for frame in frames:
        if len(chunk) == MAX_RECORDS:
            raise ValueError("Telemetry requires 1--256 frames")
        if chunk:
            previous = chunk[-1]
            if (
                frame.episode_id != previous.episode_id
                or frame.sequence != previous.sequence + 1
                or frame.time_ns < previous.time_ns
            ):
                raise ValueError("Telemetry episode, sequence or clock discontinuity")
        line = frame.to_json().encode("utf-8") + b"\n"
        size += len(line)
        if size > MAX_BYTES:
            raise ValueError("Storage byte quota exceeded")
        chunk.append(frame)
        encoded.append(line)
    if not chunk:
        raise ValueError("Telemetry requires 1--256 frames")
    return tuple(chunk), b"".join(encoded)


def check_cursor(frames: tuple[Frame, ...], memory: Memory) -> None:
    last = frames[-1]
    if (memory.episode_id, memory.sequence) != (last.episode_id, last.sequence):
        raise ValueError("Checkpoint cursor does not match final telemetry frame")


def write_bundle(
    path: Path, frames: Iterable[Frame], memory: Memory, *, source_sha256: str | None = None
) -> dict[str, Any]:
    """Create one sealed chunk; preserve existing destinations and failed writes."""
    if source_sha256 is not None and (
        not isinstance(source_sha256, str)
        or len(source_sha256) != 64
        or any(value not in "0123456789abcdef" for value in source_sha256)
    ):
        raise ValueError("Invalid migration source SHA256")
    chunk, raw = encode_frames(frames)
    check_cursor(chunk, memory)
    if type(memory.capacity) is not int or not 1 <= memory.capacity <= MAX_RECORDS:
        raise ValueError("Checkpoint record quota exceeded")
    if type(memory.max_bytes) is not int or not 1 <= memory.max_bytes <= MAX_BYTES:
        raise ValueError("Checkpoint byte quota must be within the storage profile")
    path.mkdir(exist_ok=False)
    with (path / "frames.jsonl").open("xb") as handle:
        handle.write(raw)
    memory.save(path / "memory.json")
    checkpoint = bounded_read(path / "memory.json", MAX_BYTES)
    Memory.load(path / "memory.json", memory.encoder.identity, MAX_RECORDS, MAX_BYTES)
    manifest = {
        "schema_version": 1,
        "frame_count": len(chunk),
        "source_sha256": source_sha256,
        "files": {
            name: {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
            for name, data in (("frames.jsonl", raw), ("memory.json", checkpoint))
        },
    }
    # The completion marker must not exist when any preceding write/validation fails.
    with (path / "manifest.json").open("xb") as handle:
        handle.write(canonical(manifest))
    return manifest


def read_bundle(path: Path, expected_encoder_id: str) -> tuple[tuple[Frame, ...], Memory]:
    """Reject unsealed or invalid chunks before returning telemetry or memory."""
    manifest = strict_json(bounded_read(path / "manifest.json", 4096).decode("utf-8"))
    if (
        not isinstance(manifest, dict)
        or set(manifest) != {"schema_version", "frame_count", "source_sha256", "files"}
        or type(manifest["schema_version"]) is not int
        or manifest["schema_version"] != 1
        or type(manifest["frame_count"]) is not int
        or not 1 <= manifest["frame_count"] <= MAX_RECORDS
    ):
        raise ValueError("Unsupported telemetry manifest")
    source = manifest["source_sha256"]
    if source is not None and (
        not isinstance(source, str)
        or len(source) != 64
        or any(value not in "0123456789abcdef" for value in source)
    ):
        raise ValueError("Invalid migration source SHA256")
    files = manifest["files"]
    if not isinstance(files, dict) or set(files) != {"frames.jsonl", "memory.json"}:
        raise ValueError("Unexpected bundle files")
    contents = {}
    for name in ("frames.jsonl", "memory.json"):
        data = bounded_read(path / name, MAX_BYTES)
        expected = files[name]
        if (
            not isinstance(expected, dict)
            or set(expected) != {"bytes", "sha256"}
            or type(expected["bytes"]) is not int
            or expected["bytes"] != len(data)
            or expected["sha256"] != hashlib.sha256(data).hexdigest()
        ):
            raise ValueError("Bundle file size/checksum mismatch")
        contents[name] = data
    raw = contents["frames.jsonl"]
    if not raw.endswith(b"\n") or raw.count(b"\n") != manifest["frame_count"]:
        raise ValueError("Telemetry line count or completion mismatch")
    frames, encoded = encode_frames(Frame.from_json(line.decode("utf-8")) for line in BytesIO(raw))
    if encoded != raw:
        raise ValueError("Telemetry must use canonical Frame JSON lines")
    memory = Memory.load(path / "memory.json", expected_encoder_id, MAX_RECORDS, MAX_BYTES)
    check_cursor(frames, memory)
    return frames, memory


def migrate_imu(source: Path, destination: Path, memory: Memory) -> dict[str, Any]:
    """Project legacy IMU packets into a new chunk without copying audit/actions."""
    raw = bounded_read(source, 4 * MAX_BYTES)

    def packets() -> Iterable[Frame]:
        for line in BytesIO(raw):
            row = strict_json(line.decode("utf-8"))
            if not isinstance(row, dict) or "packet" not in row:
                raise ValueError("Legacy IMU row requires a packet")
            yield Frame.from_dict(row["packet"])

    return write_bundle(
        destination, packets(), memory, source_sha256=hashlib.sha256(raw).hexdigest()
    )
