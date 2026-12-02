"""Contracts for the preregistered contact-ray experiment."""

from typing import Any

from d4x.contact_rays import collect, counts, threshold


def test_first_contact_and_shared_windows() -> None:
    rows = collect(65200, (1.0, 1.0))
    assert rows
    assert sum(r["contact"] for r in rows) <= 1
    assert not any(r["contact"] for r in rows[:-1])
    assert all(r["nine"] <= r["three"] for r in rows)
    assert all(
        r["safety"] == ["accepted", "accepted"] or (r is rows[-1] and r["safety"] == ["accepted"])
        for r in rows
    )


def test_threshold_conservative_ties() -> None:
    rows = [{"three": 1.0, "contact": False} for _ in range(20)]
    rows.append({"three": 0.0, "contact": True})
    cutoff = threshold(rows, "three")
    assert cutoff == 1.0
    assert counts(rows, "three", cutoff) == {"positive": 1, "negative": 20, "tp": 1, "fp": 0}


def test_sampling_precedes_each_outcome(monkeypatch: Any) -> None:
    from types import SimpleNamespace

    from d4x import contact_rays

    events = []

    class FakeEnv:
        def __init__(self, config: Any) -> None:
            self.done = False
            self.steps = 0

        def reset(self, *, seed: int) -> None:
            pass

        def range_at(self, angle: float) -> float:
            events.append("range")
            return 1.0

        def observe(self) -> Any:
            events.append("observe")
            return SimpleNamespace(ranges_m=(1.0, 1.0, 1.0))

        def step(self, command: Any) -> Any:
            events.append("step")
            self.steps += 1
            return SimpleNamespace(safety="accepted", collision=self.steps == 2)

    monkeypatch.setattr(contact_rays, "GroundEnv", FakeEnv)
    rows = collect(1, (1.0, 1.0))
    assert len(rows) == 1 and rows[0]["contact"]
    assert events == ["range"] * 9 + ["observe", "step", "step"]
