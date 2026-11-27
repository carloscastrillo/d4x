"""Contracts for the paired reachability audit."""

from pathlib import Path

from d4x import reachability_audit as audit


def test_repertoire_and_incident_exclusion() -> None:
    assert len(audit.SETS["baseline"]) == 64
    assert len(audit.SETS["richer"]) == 343
    assert set(audit.SETS["baseline"]) < set(audit.SETS["richer"])
    noop = ((0.0, 0.0),) * 3
    arc = ((0.0, 0.9),) * 3
    scenes = [
        {
            "seed": 1,
            "candidates": [
                {"plan": noop, "safe": True, "steps": [{"observed_m": 2.0}]},
                {"plan": arc, "safe": False, "steps": [{"observed_m": 0.65}]},
            ],
        }
    ]
    report = audit.summarize(scenes)
    assert report["modes"]["richer"]["ceiling_count"] == 0
    assert report["modes"]["richer"]["candidate_incidents"] == 1
    assert not report["gate_passed"]


def test_exact_replay(tmp_path: Path) -> None:
    first, second = tmp_path / "a", tmp_path / "b"
    audit.run(first, range(28500, 28501))
    audit.run(second, range(28500, 28501))
    assert all(p.read_bytes() == (second / p.name).read_bytes() for p in first.iterdir())
