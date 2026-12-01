import io
from typing import Any

import pytest

from d4x.exploration_burst import execute_schedule, trial
from d4x.reaching import InverseMemory
from d4x.sim import Action


def test_paired_schedule_and_frozen_memory() -> None:
    memory = InverseMemory(1)
    memory.record([0.2, 0.3, 0.4], [0.5, 0.6, 0.7], [0.25, -0.5])
    memory.freeze()
    rows = trial(
        memory,
        [[0.5, 0.6, 0.7]],
        "progress",
        11,
        64400,
        {"burst": (0.2, 2), "full": (0.2, 20), "duplicate": (0, 20)},
        io.StringIO(),
    )
    assert all(r["steps"] == 20 for r in rows.values())
    assert rows["burst"]["proposed_changed_ticks"] == 2
    assert rows["full"]["proposed_changed_ticks"] == 20
    assert rows["duplicate"]["response"] == 0
    assert all(
        t["proposed"] == rows["burst"]["base_parameters"] for t in rows["burst"]["trace"][2:]
    )
    assert rows["burst"]["parameters"] == rows["full"]["parameters"]
    assert rows["burst"]["noise"] == rows["zero"]["noise"]
    assert execute_schedule((0, 0), (0, 0), 0, 64400)["steps"] == 20


def test_duplicate_arms_are_independent(monkeypatch: pytest.MonkeyPatch) -> None:
    memory = InverseMemory(1)
    memory.record([0.2, 0.3, 0.4], [0.5, 0.6, 0.7], [0.25, -0.5])
    memory.freeze()
    calls: list[int] = []

    def tracked(base: Action, changed: Action, duration: int, scene: int) -> dict[str, Any]:
        calls.append(duration)
        return execute_schedule(base, changed, duration, scene)

    monkeypatch.setattr("d4x.exploration_burst.execute_schedule", tracked)
    trial(
        memory,
        [[0.5, 0.6, 0.7]],
        "progress",
        11,
        64400,
        {"burst": (0, 2), "full": (0, 20), "fixed": (0.2, 20)},
        io.StringIO(),
    )
    assert calls == [0, 2, 20, 20]
