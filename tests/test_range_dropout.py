"""Known-scene development tests for the dropout study."""

from d4x.preventive_advance import guard_observation
from d4x.range_dropout import Fault
from d4x.sim import Observation
from d4x.supervised_reaching import attempt


def test_invalid_cancellation_is_exact() -> None:
    result = guard_observation(None, (0.9, 0.3), 0)
    assert sum(result) == 0
    assert guard_observation(None, (-0.9, -0.3), 0) == (-0.9, -0.3)
    assert guard_observation(None, (1, -1), 0) == (1, -1)
    sample = Observation(0, (1, 1, 1), 1)
    assert guard_observation(sample, (0.9, 0.3), 0) == (0.9, 0.3)


def test_fault_windows_and_integrated_route() -> None:
    held = Fault("held")
    sample = Observation(0, (1, 1, 1), 1)
    values = [held.guard(sample, (0.9, 0.3)) for _ in range(27)]
    assert values[5] == values[6] == values[7] == (0.9, 0.3)
    assert all(sum(values[t]) == 0 for t in range(8, 12))
    assert values[12] == (0.9, 0.3)
    assert values[20] == values[21] == (0.9, 0.3)
    assert all(sum(values[t]) == 0 for t in range(22, 26))
    assert values[26] == (0.9, 0.3)
    assert held.counts["window"] == 12
    assert held.counts["held_valid"] == 4 and held.counts["held_stale"] == 8
    for mode in ("clean", "absent", "held"):
        fault = Fault(mode)
        result = attempt(
            1, [0, 0, 0], lambda obs: (0.9, 0.3), guard=fault.guard, on_step=fault.record
        )
        assert result["ticks"] > 26 and not result["unexpected_stop"]
        assert fault.counts["invalid_positive"] == 0
        assert fault.counts["window"] == (0 if mode == "clean" else 12)
    assert attempt(1, [0, 0, 0], lambda obs: (0.5, 0.5)) == attempt(
        1, [0, 0, 0], lambda obs: (0.5, 0.5), on_step=lambda tick, step: None
    )
