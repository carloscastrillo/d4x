"""Development tests for the fixed preventive limit."""

from d4x.preventive_advance import guard
from d4x.sim import Observation
from d4x.supervised_reaching import attempt


def test_guard_boundary_and_wheel_limits() -> None:
    near = Observation(0, (0.18, 1, 1), 1)
    far = Observation(0, (0.180001, 1, 1), 1)
    assert guard(far, (1, 0.5)) == (1, 0.5)
    assert guard(near, (1, 0.5)) == (0.25, -0.25)
    assert guard(near, (-0.5, -1)) == (-0.5, -1)
    assert guard(near, (1, -1)) == (1, -1)
    for left in (-1.0, -0.5, 0.0, 0.5, 1.0):
        for right in (-1.0, -0.5, 0.0, 0.5, 1.0):
            result = guard(near, (left, right))
            assert all(-1 <= v <= 1 for v in result)
            assert abs((result[1] - result[0]) - (right - left)) < 1e-12


def test_guarded_route_and_default_unchanged() -> None:
    goal = [0.0, 0.0, 0.0]
    original = attempt(3, goal, lambda obs: (0.5, 0.5))
    explicit = attempt(3, goal, lambda obs: (0.5, 0.5), guard=None)
    guarded = attempt(3, goal, lambda obs: (0.5, 0.5), guard=guard)
    assert original == explicit and "interventions" not in original
    assert guarded["interventions"] > 0
    assert not guarded["unexpected_stop"] and not guarded["zero_failed"]
