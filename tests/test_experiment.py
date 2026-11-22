import csv
import hashlib
import json
import math
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from d4x.experiment import run


def test_full_offline_benchmark_is_reproducible_and_evidence_is_consistent(tmp_path: Path) -> None:
    config = Path("experiments/baseline.toml")
    first, second = tmp_path / "first", tmp_path / "second"
    run(config, first)
    run(config, second)
    assert {p.name: p.read_bytes() for p in first.iterdir()} == {
        p.name: p.read_bytes() for p in second.iterdir()
    }
    manifest = json.loads((first / "manifest.json").read_text())
    for name, digest in manifest["artifacts_sha256"].items():
        assert hashlib.sha256((first / name).read_bytes()).hexdigest() == digest
    with (first / "episodes.csv").open(newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 10
    initial_records: dict[tuple[str, str], tuple[object, object]] = {}
    for row in rows:
        records = [
            json.loads(line)
            for line in (first / f"{row['policy']}-{row['seed']}.jsonl").read_text().splitlines()
        ]
        assert len(records) == int(row["steps"]) == 400
        assert sum(r["result"]["collision"] for r in records) == int(row["collision_steps"])
        assert sum(r["result"]["energy_used_j"] for r in records) == pytest.approx(
            float(row["energy_j"])
        )
        assert records[-1]["result"]["truncated"]
        assert all(not r["result"]["terminated"] for r in records)
        assert set(records[0]["observation"]) == {"time_s", "ranges_m", "energy_fraction"}
        assert "truth_after" in records[0]
        if row["policy"] == "random":
            assert records[0]["result"]["proposed"][0] != pytest.approx(
                records[0]["truth_before"][2] / math.pi
            )
        initial_records[row["policy"], row["seed"]] = (
            records[0]["truth_before"],
            records[0]["observation"],
        )
        svg = ET.parse(first / f"{row['policy']}-{row['seed']}.svg")
        assert len(svg.findall("{http://www.w3.org/2000/svg}circle")) == 6
    for seed in range(5):
        assert initial_records["random", str(seed)] == initial_records["heuristic", str(seed)]
    with pytest.raises(FileExistsError):
        run(config, first)


@pytest.mark.parametrize("seeds", ["[0, 0, 1, 2, 3]", "[0, 1]", "[0, 1, 2, 3, true]"])
def test_invalid_protocol_does_not_create_artifacts(tmp_path: Path, seeds: str) -> None:
    config = tmp_path / "invalid.toml"
    config.write_text(f"seeds = {seeds}\n[environment]\n", encoding="utf-8")
    output = tmp_path / "output"
    with pytest.raises(ValueError, match="seeds"):
        run(config, output)
    assert not output.exists()


def test_fractional_arena_counts_partial_edge_cells(tmp_path: Path) -> None:
    config = tmp_path / "fractional.toml"
    config.write_text(
        "seeds = [0, 1, 2, 3, 4]\n[environment]\narena_m = 4.25\nmax_steps = 1\n",
        encoding="utf-8",
    )
    run(config, tmp_path / "run")
    with (tmp_path / "run" / "episodes.csv").open(newline="") as handle:
        rows = list(csv.DictReader(handle))
    # One sampled cell per episode; the arena has 9 x 9 cells, including partial edges.
    assert all(float(row["coverage_fraction"]) == pytest.approx(1 / 81) for row in rows)
