"""Contracts for the frozen horizon comparison."""

from itertools import product
from pathlib import Path

import pytest

from d4x import four_step_audit as audit
from d4x.reachability_audit import RICH


def test_enumeration_and_noop_extension() -> None:
    assert len(audit.PLANS) == 2401
    assert len({p[:3] for p in audit.PLANS}) == 343
    noop = RICH.index((0.0, 0.0))
    assert all((*prefix, noop) in audit.PLANS for prefix in product(range(7), repeat=3))


def test_prefix_gating_and_endpoint() -> None:
    good = [(0, 0), (0, 0), "accepted", False, 2.0]
    third = [(0, 0), (0, 0), "accepted", False, 0.65]
    bad = [(0, 0), (0, 0), "clipped", False, 1.0]
    candidates: list[list[object]] = [[p, [good, good, third, bad]] for p in audit.PLANS]
    # One safe fourth step reaches the second goal; the first prefix remains safe
    # despite the incident on its fourth command.
    candidates[1] = [audit.PLANS[1], [good, good, third, [(0, 0), (0, 0), "accepted", False, 1.0]]]
    result = audit.summarize([{"seed": 1, "candidates": candidates}])
    assert result["modes"]["three"]["ceiling_count"] == 1
    assert result["modes"]["three"]["candidate_incidents"] == 0
    assert result["modes"]["four"]["ceiling_count"] == 1
    assert result["modes"]["four"]["candidate_incidents"] == 2400
    assert result["audited_steps"] == 9604


def test_replay_and_no_overwrite(tmp_path: Path) -> None:
    first, second = tmp_path / "first", tmp_path / "second"
    audit.run(first, range(28900, 28901))
    audit.run(second, range(28900, 28901))
    assert all(p.read_bytes() == (second / p.name).read_bytes() for p in first.iterdir())
    with pytest.raises(FileExistsError):
        audit.run(first, range(28900, 28901))
