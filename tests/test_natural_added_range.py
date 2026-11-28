import json
import socket
from pathlib import Path

import pytest

from d4x.natural_added_range import OFFSET, run, select


def test_offline_replay_and_selector(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    assert select((-OFFSET, OFFSET), (1.2, 1.0)) == "negative"
    assert select((-OFFSET, OFFSET), (1.05, 1.0)) == "positive"
    assert select((-OFFSET, OFFSET), (1.0, 1.2)) == "positive"

    def denied(*args: object, **kwargs: object) -> None:
        raise AssertionError("network forbidden")

    monkeypatch.setattr(socket, "socket", denied)
    monkeypatch.setattr(socket, "create_connection", denied)
    monkeypatch.setattr(socket, "getaddrinfo", denied)
    first, second = tmp_path / "first", tmp_path / "second"
    report = run(first)
    assert report == run(second)
    for path in first.iterdir():
        assert path.read_bytes() == (second / path.name).read_bytes()
    rows = json.loads((first / "scenes.json").read_text())
    assert len(rows) == 240
    assert [len(rows[0]["profiles_m"][name]) for name in ("compact9", "compact10", "full17")] == [
        9,
        10,
        17,
    ]
    for row in rows:
        for choice in row["choices"].values():
            assert choice in ("positive", "negative")
        assert set(row["candidates"]) == {"positive", "negative"}
