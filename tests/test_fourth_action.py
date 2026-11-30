from pathlib import Path

import pytest

from d4x.fourth_action import NOOP, fourth, run


def test_fourth_conditions() -> None:
    initial = (1.5,) * 9
    improved = (1.2,) * 9
    step = {"executed": (0.45, 0.45), "safety": "accepted", "collision": False}
    assert fourth(initial, improved, 1.0, [step])["conditional"] == (0.45, 0.45)
    assert fourth(initial, (1.05,) * 9, 1.0, [step])["conditional"] == NOOP
    assert fourth(initial, improved, 1.0, [{**step, "collision": True}])["repeat"] == NOOP
    assert fourth(initial, initial, 1.0, [step])["conditional"] == NOOP


def test_replay_and_no_overwrite(tmp_path: Path) -> None:
    first, second = tmp_path / "a", tmp_path / "b"
    assert run(first, range(12, 13)) == run(second, range(12, 13))
    for file in first.iterdir():
        assert file.read_bytes() == (second / file.name).read_bytes()
    with pytest.raises(FileExistsError):
        run(first, range(12, 13))
