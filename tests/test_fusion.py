"""Check causal alignment against known times/values and actual faulty IMU replay."""

import hashlib
from dataclasses import replace
from pathlib import Path

import pytest

from d4x.fusion import Synchronizer
from d4x.fusion_experiment import read_protocol, run
from d4x.observations import Channel, Frame


def templates() -> tuple[Channel, ...]:
    return (
        Channel("range", 0, "body", "m", (91.0, 92.0), "range-v1", 0.8),
        Channel("gyro", 0, "body", "rad/s", (93.0,), "gyro-v1"),
    )


def test_known_capture_ages_inclusive_boundary_and_skew() -> None:
    expected = templates()
    sync = Synchronizer("ep", expected, {"range": 10, "gyro": 30})
    sync.push(Frame("ep", 0, 12, (replace(expected[0], time_ns=5, values=(1.0, 2.0)),)))
    sync.push(Frame("ep", 1, 14, (replace(expected[1], time_ns=10, values=(3.0,)),)))
    aligned = sync.sample(15)
    assert [channel.values for channel in aligned.frame.channels] == [(1.0, 2.0), (3.0,)]
    assert [age.age_ns for age in aligned.ages] == [10, 5]
    assert [age.state for age in aligned.ages] == ["fresh", "fresh"]
    assert aligned.capture_skew_ns == 5
    assert [channel.time_ns for channel in aligned.frame.channels] == [5, 10]
    stale = sync.sample(16)
    assert stale.frame.channels[0].values == (None, None)
    assert stale.frame.channels[0].confidence is None
    assert stale.ages[0].state == "stale" and stale.ages[0].age_ns == 11
    assert stale.frame.channels[1].values == (3.0,)
    assert stale.capture_skew_ns == 0
    assert Frame.from_dict(stale.to_dict()["packet"]) == stale.frame


def test_unseen_partial_missing_and_recovery_never_invent_values() -> None:
    expected = templates()
    sync = Synchronizer("ep", expected, {"range": 10, "gyro": 10})
    unseen = sync.sample(0)
    assert all(not any(channel.valid) for channel in unseen.frame.channels)
    assert all(age.age_ns is None and age.state == "unseen" for age in unseen.ages)
    assert unseen.capture_skew_ns is None and sync.buffered_channels == 0
    sync.push(Frame("ep", 3, 1, (replace(expected[0], time_ns=1, values=(2.0, None)),)))
    assert sync.sample(1).ages[0].state == "partial"
    sync.push(Frame("ep", 5, 2, (replace(expected[0], time_ns=2, values=(None, None)),)))
    missing = sync.sample(2)
    assert missing.ages[0].state == "missing"
    assert missing.frame.channels[0].values == (None, None)
    sync.push(Frame("ep", 8, 3, (replace(expected[0], time_ns=3, values=(4.0, 5.0)),)))
    assert sync.sample(3).frame.channels[0].values == (4.0, 5.0)
    assert sync.buffered_channels == 1


def test_late_older_capture_cannot_roll_back_or_reage_a_reading() -> None:
    channel = templates()[0]
    sync = Synchronizer("ep", (channel,), {"range": 5})
    fresh = replace(channel, time_ns=10, values=(1.0, 2.0))
    sync.push(Frame("ep", 0, 10, (fresh,)))
    assert sync.push(Frame("ep", 1, 12, (replace(fresh, time_ns=4, values=(8.0, 9.0)),))) == (
        "range",
    )
    assert sync.sample(12).frame.channels[0] == fresh
    sync.push(Frame("ep", 2, 14, (fresh,)))
    assert sync.sample(16).ages[0].state == "stale"
    assert sync.sample(16).frame.channels[0].time_ns == 10


def test_invalid_packet_is_atomic_including_its_ordering_cursor() -> None:
    expected = templates()
    sync = Synchronizer("ep", expected, {"range": 10, "gyro": 10})
    original = replace(expected[0], time_ns=1, values=(1.0, 2.0))
    sync.push(Frame("ep", 0, 1, (original,)))
    invalid = Frame(
        "ep",
        1,
        2,
        (replace(original, time_ns=2), replace(expected[1], time_ns=2, calibration_id="other")),
    )
    with pytest.raises(ValueError, match="calibration"):
        sync.push(invalid)
    assert sync.sample(2).frame.channels[0] == original
    assert sync.buffered_channels == 1
    sync.push(Frame("ep", 1, 2, (replace(expected[1], time_ns=2),)))
    assert sync.buffered_channels == 2
    with pytest.raises(ValueError, match="Conflicting"):
        sync.push(Frame("ep", 2, 3, (replace(original, values=(8.0, 9.0)),)))
    assert sync.sample(3).frame.channels[0] == original


def test_episode_packet_and_tick_order_guards() -> None:
    channel = templates()[0]
    sync = Synchronizer("ep", (channel,), {"range": 10})
    sync.push(Frame("ep", 0, 2, (channel,)))
    for packet in (
        Frame("other", 1, 3, (channel,)),
        Frame("ep", 0, 3, (channel,)),
        Frame("ep", 1, 1, (channel,)),
    ):
        with pytest.raises(ValueError):
            sync.push(packet)
    with pytest.raises(ValueError, match="Cannot sample"):
        sync.sample(1)
    sync.sample(4)
    with pytest.raises(ValueError, match="Cannot sample"):
        sync.sample(3)
    other = Synchronizer("other", (channel,), {"range": 10})
    assert other.sample(0).ages[0].state == "unseen"
    sync.push(Frame("ep", 3, 3, (channel,)))
    assert sync.sample(4).ages[0].age_ns == 4


@pytest.mark.parametrize("budgets", [{}, {"range": True}, {"range": -1}, {"extra": 1}])
def test_invalid_budgets_fail_at_boundary(budgets: dict[str, int]) -> None:
    with pytest.raises(ValueError):
        Synchronizer("ep", (templates()[0],), budgets)


def test_protocol_rejects_unreached_fault_and_reserved_scene(tmp_path: Path) -> None:
    original = Path("experiments/fusion.toml").read_text(encoding="utf-8")
    for text, reason in (
        (original.replace("late_range_step = 80", "late_range_step = 81"), "Fault must coincide"),
        (original.replace("scenes = [20000, 20001]", "scenes = [100]"), "reserved scenes"),
    ):
        path = tmp_path / "invalid.toml"
        path.write_text(text, encoding="utf-8")
        with pytest.raises(ValueError, match=reason):
            read_protocol(path)


def test_full_frozen_fault_replay_is_exact(tmp_path: Path) -> None:
    first, replay = tmp_path / "first", tmp_path / "replay"
    report = run(Path("experiments/fusion.toml"), Path("experiments/imu.toml"), first)
    assert report == run(Path("experiments/fusion.toml"), Path("experiments/imu.toml"), replay)
    assert report["gate_passed"] and len(report["episodes"]) == 4
    for row in report["episodes"]:
        assert row["ticks"] == 200 and row["input_packets"] == 690
        assert row["status_counts"]["gyro"]["stale"] == 49
        assert row["status_counts"]["ranges"]["stale"] == 2
        assert row["status_counts"]["ranges"]["partial"] == 2
        assert row["status_counts"]["accel"]["missing"] == 1
        assert row["status_counts"]["ranges"]["unseen"] == 1
        assert row["status_counts"]["energy"]["unseen"] == 4
        assert row["baseline_stale_valid"]["gyro"] == 49
        assert row["baseline_stale_valid"]["ranges"] == 3
        assert row["baseline_capture_regressions"] == 1
        assert row["aligned_capture_regressions"] == row["freshness_or_mask_violations"] == 0
        assert row["ignored_older"]["ranges"] == 1
        assert row["maximum_buffered_channels"] == 5
        assert row["maximum_capture_skew_ns"] == 400_000_000
        assert row["gyro_first_recovery_step"] == 100
    assert {path.name for path in first.iterdir()} == {path.name for path in replay.iterdir()}
    for path in first.iterdir():
        with path.open("rb") as a, (replay / path.name).open("rb") as b:
            assert (
                hashlib.file_digest(a, "sha256").digest()
                == hashlib.file_digest(b, "sha256").digest()
            )
    with pytest.raises(FileExistsError):
        run(Path("experiments/fusion.toml"), Path("experiments/imu.toml"), first)
