import hashlib
import io
import json
from dataclasses import replace
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from d4x.imu import BiasFit, Noise, episode
from d4x.memory import Encoder, Memory, canonical
from d4x.observations import Channel, Frame
from d4x.sim import Config
from d4x.storage import MAX_BYTES, MAX_RECORDS, migrate_imu, read_bundle, write_bundle

WIRE = (
    '{"channels":[{"calibration_id":null,"confidence":null,"frame_id":"body",'
    '"name":"range","time_ns":3,"unit":"m","valid":[true,false],'
    '"values":[0.5,null]}],"episode_id":"e","schema_version":1,"sequence":1,"time_ns":5}\n'
)


def memory_at(episode_id: str = "e", sequence: int = 1) -> Memory:
    model = Encoder(np.zeros(2), np.ones(2), np.eye(2, 3), np.eye(2) * 0.5, 0.5)
    memory = Memory(model, 2, MAX_BYTES)
    for step in range(1, sequence + 1):
        memory.advance(np.array([0.1, 0.2]), episode_id, step)
        memory.remember(np.array([0.1, 0.2, 0.3]))
    return memory


def reseal(path: Path, name: str, data: bytes) -> None:
    (path / name).write_bytes(data)
    manifest = json.loads((path / "manifest.json").read_text())
    manifest["files"][name] = {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
    (path / "manifest.json").write_text(json.dumps(manifest))


def test_literal_wire_compatibility_and_create_only_destination(tmp_path: Path) -> None:
    frame = Frame("e", 1, 5, (Channel("range", 3, "body", "m", (0.5, None)),))
    memory = memory_at()
    path = tmp_path / "bundle"
    write_bundle(path, [frame], memory)
    assert (path / "frames.jsonl").read_bytes() == WIRE.encode()
    restored, checkpoint = read_bundle(path, memory.encoder.identity)
    assert restored == (frame,) and checkpoint.sequence == 1
    with pytest.raises(FileExistsError):
        write_bundle(path, [frame], memory)
    assert (path / "frames.jsonl").read_bytes() == WIRE.encode()


def test_real_imu_migration_replays_and_preserves_exact_memory_continuation(tmp_path: Path) -> None:
    source = tmp_path / "legacy.jsonl"
    handle = io.StringIO()
    episode(
        Config(max_steps=3),
        Noise((0, 0, 0), (0, 0, 0), 0, 0, 9.80665),
        BiasFit((0, 0, 0), (0, 0, 0), 2),
        11,
        20000,
        "random",
        handle,
    )
    original = handle.getvalue().encode()
    source.write_bytes(original)
    packets = [row["packet"] for row in map(json.loads, handle.getvalue().splitlines())]
    memory = memory_at(packets[-1]["episode_id"], 3)
    memory.freeze()
    for name in ("first", "replay"):
        manifest = migrate_imu(source, tmp_path / name, memory)
        assert manifest["source_sha256"] == hashlib.sha256(original).hexdigest()
        frames, restored = read_bundle(tmp_path / name, memory.encoder.identity)
        assert [frame.to_dict() for frame in frames] == packets
        np.testing.assert_array_equal(restored.state, memory.state)
        np.testing.assert_array_equal(restored.recall(), memory.recall())
        assert restored.frozen
        expected = memory.encoder.next(np.array([0.7, -0.1]), memory.state)
        np.testing.assert_array_equal(
            restored.advance(np.array([0.7, -0.1]), frames[-1].episode_id, 4), expected
        )
    assert source.read_bytes() == original
    first, replay = tmp_path / "first", tmp_path / "replay"
    for name in ("frames.jsonl", "memory.json", "manifest.json"):
        assert (first / name).read_bytes() == (replay / name).read_bytes()
    rows = [json.loads(line) for line in (first / "frames.jsonl").read_text().splitlines()]
    assert all(
        set(row) == {"schema_version", "episode_id", "sequence", "time_ns", "channels"}
        for row in rows
    )


@pytest.mark.parametrize("fault", ["empty", "gap", "duplicate", "clock", "episode", "cursor"])
def test_invalid_order_and_cursor_fail_before_creating_destination(
    tmp_path: Path, fault: str
) -> None:
    frame = Frame.from_json(WIRE)
    memory = memory_at()
    frames = [frame]
    if fault == "empty":
        frames = []
    elif fault == "cursor":
        memory.advance(np.zeros(2), "e", 2)
    else:
        following = replace(frame, sequence=2)
        if fault == "gap":
            following = replace(following, sequence=3)
        elif fault == "duplicate":
            following = frame
        elif fault == "clock":
            following = replace(following, time_ns=4)
        else:
            following = replace(following, episode_id="other")
        frames.append(following)
    with pytest.raises(ValueError, match="frames|discontinuity|cursor"):
        write_bundle(tmp_path / "invalid", frames, memory)
    assert not (tmp_path / "invalid").exists()


def test_exact_storage_boundaries_and_bounded_iterator_consumption(tmp_path: Path) -> None:
    frame = Frame.from_json(WIRE)
    memory = memory_at()
    channel = replace(frame.channels[0], frame_id="body" + "x" * (MAX_BYTES - len(WIRE.encode())))
    write_bundle(tmp_path / "exact", [replace(frame, channels=(channel,))], memory)
    assert (tmp_path / "exact" / "frames.jsonl").stat().st_size == MAX_BYTES
    assert len(read_bundle(tmp_path / "exact", memory.encoder.identity)[0]) == 1
    oversized = replace(frame, channels=(replace(channel, frame_id=channel.frame_id + "x"),))
    consumed_bytes = 0

    def oversized_frames() -> Any:
        nonlocal consumed_bytes
        while True:
            consumed_bytes += 1
            yield oversized

    with pytest.raises(ValueError, match="byte quota"):
        write_bundle(tmp_path / "overflow", oversized_frames(), memory)
    assert consumed_bytes == 1
    memory.max_bytes = MAX_BYTES + 1
    with pytest.raises(ValueError, match="byte quota"):
        write_bundle(tmp_path / "large_quota", [frame], memory)
    assert not (tmp_path / "large_quota").exists()
    memory.max_bytes = MAX_BYTES
    consumed = 0

    def frames() -> Any:
        nonlocal consumed
        while True:
            consumed += 1
            yield replace(frame, sequence=consumed)

    memory = memory_at(sequence=MAX_RECORDS)
    write_bundle(
        tmp_path / "count", (replace(frame, sequence=i) for i in range(1, MAX_RECORDS + 1)), memory
    )
    assert len(read_bundle(tmp_path / "count", memory.encoder.identity)[0]) == MAX_RECORDS
    with pytest.raises(ValueError, match="1--256"):
        write_bundle(tmp_path / "many", frames(), memory)
    assert consumed == MAX_RECORDS + 1
    memory.capacity = MAX_RECORDS + 1
    with pytest.raises(ValueError, match="record quota"):
        write_bundle(tmp_path / "capacity", [replace(frame, sequence=MAX_RECORDS)], memory)


@pytest.mark.parametrize(
    "fault",
    [
        "version",
        "boolean",
        "checksum",
        "missing",
        "unsealed",
        "truncated",
        "json",
        "nested",
        "cursor",
        "manifest_quota",
        "telemetry_quota",
        "memory_quota",
    ],
)
def test_reader_rejects_corrupt_unsupported_and_incomplete_chunks(
    tmp_path: Path, fault: str
) -> None:
    memory = memory_at()
    path = tmp_path / "bundle"
    write_bundle(path, [Frame.from_json(WIRE)], memory)
    manifest = json.loads((path / "manifest.json").read_text())
    expected = "size/checksum"
    if fault in ("version", "boolean"):
        manifest["schema_version"] = 2 if fault == "version" else True
        (path / "manifest.json").write_text(json.dumps(manifest))
        expected = "Unsupported telemetry"
    elif fault == "checksum":
        (path / "frames.jsonl").write_bytes(WIRE.replace("0.5", "0.6").encode())
    elif fault in ("missing", "unsealed"):
        (path / ("memory.json" if fault == "missing" else "manifest.json")).unlink()
    elif fault == "truncated":
        reseal(path, "frames.jsonl", WIRE[:-1].encode())
        expected = "completion"
    elif fault == "json":
        reseal(path, "frames.jsonl", b"{broken}\n")
        expected = "property name"
    elif fault == "nested":
        reseal(
            path, "frames.jsonl", WIRE.replace('"schema_version":1', '"schema_version":2').encode()
        )
        expected = "Unsupported observation"
    elif fault == "cursor":
        checkpoint = path / "memory.json"
        checkpoint.unlink()
        memory_at("other").save(checkpoint)
        reseal(path, "memory.json", checkpoint.read_bytes())
        expected = "cursor"
    else:
        name, limit = {
            "manifest_quota": ("manifest.json", 4096),
            "telemetry_quota": ("frames.jsonl", MAX_BYTES),
            "memory_quota": ("memory.json", MAX_BYTES),
        }[fault]
        (path / name).write_bytes(b" " * (limit + 1))
        expected = "byte quota"
    if fault in ("missing", "unsealed"):
        with pytest.raises(FileNotFoundError):
            read_bundle(path, memory.encoder.identity)
    else:
        with pytest.raises(ValueError, match=expected):
            read_bundle(path, memory.encoder.identity)


def test_nested_checkpoint_version_and_encoder_binding_are_not_bypassed_by_manifest(
    tmp_path: Path,
) -> None:
    memory = memory_at()
    path = tmp_path / "bundle"
    write_bundle(path, [Frame.from_json(WIRE)], memory)
    with pytest.raises(ValueError, match="different encoder"):
        read_bundle(path, "f" * 64)
    document = json.loads((path / "memory.json").read_text())
    document["schema_version"] = 2
    body = {key: document[key] for key in ("schema_version", "payload")}
    document["sha256"] = hashlib.sha256(canonical(body)).hexdigest()
    reseal(path, "memory.json", canonical(document))
    with pytest.raises(ValueError, match="Unsupported memory"):
        read_bundle(path, memory.encoder.identity)


def test_failed_checkpoint_write_stays_unsealed_and_legacy_input_is_bounded(tmp_path: Path) -> None:
    memory = memory_at()
    memory.max_bytes = 1
    path = tmp_path / "partial"
    with pytest.raises(ValueError, match="byte quota"):
        write_bundle(path, [Frame.from_json(WIRE)], memory)
    assert (path / "frames.jsonl").exists() and not (path / "manifest.json").exists()
    with pytest.raises(FileNotFoundError):
        read_bundle(path, memory.encoder.identity)
    source = tmp_path / "legacy.jsonl"
    source.write_bytes(b"x" * (4 * MAX_BYTES + 1))
    with pytest.raises(ValueError, match="byte quota"):
        migrate_imu(source, tmp_path / "large", memory_at())
    source.write_text('{"audit":{"x":1}}\n')
    with pytest.raises(ValueError, match="requires a packet"):
        migrate_imu(source, tmp_path / "missing", memory_at())
    assert not (tmp_path / "large").exists() and not (tmp_path / "missing").exists()
