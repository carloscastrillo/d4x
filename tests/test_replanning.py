"""Contracts for closed-loop replanning."""

import pytest

from d4x.replanning import NOOP, observed_profile, select
from d4x.sim import Config, GroundEnv


def test_fallback_and_decreasing_horizon() -> None:
    assert select((None,) + (1.0,) * 8, 0.65, 2) == (NOOP, NOOP)
    for remaining in (1, 2, 3):
        assert len(select((1.0,) * 9, 0.65, remaining)) == remaining
    with pytest.raises(ValueError):
        select((1.0,) * 9, 0.65, 0)


def test_perturbations_are_paired_for_identical_state() -> None:
    first, second = GroundEnv(Config()), GroundEnv(Config())
    first.reset(seed=1234)
    second.reset(seed=1234)
    for condition in ("ideal", "noisy", "missing"):
        for tick in range(3):
            assert observed_profile(first, 1234, tick, condition) == observed_profile(
                second, 1234, tick, condition
            )
