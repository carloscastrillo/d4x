import math

import pytest

from d4x.competence import CompetenceSelector


def test_progress_and_variance_penalty_have_independent_expected_values() -> None:
    selector = CompetenceSelector(4, 2, 0.2, 2.0, 1)
    histories: list[list[float]] = [
        [0, 0.1, 0.5, 0.6],
        [1, 1, 1, 1],
        [0.8, 0.8, 0.2, 0.2],
        [0, 1, 1, 1],
    ]
    for goal, scores in enumerate(histories):
        for score in scores:
            selector.record(goal, score)
    assert selector.priority(0) == pytest.approx(0.5 - 2 * math.sqrt(0.005))
    assert [selector.priority(g) for g in (1, 2, 3)] == [0, 0, 0]
    for _ in range(20):
        selector.record(0, 1.0)
    assert len(selector.histories[0]) == 4
    assert selector.priority(0) == 0


def test_warmup_is_balanced_and_complete_sequences_replay() -> None:
    sequences = []
    for _ in range(2):
        selector = CompetenceSelector(3, 2, 0.2, 2, 11)
        chosen = []
        for attempt in range(90):
            goal = selector.choose()
            chosen.append(goal)
            selector.record(goal, min(attempt / 90, 1))
            if attempt < 12:
                sizes = [len(h) for h in selector.histories]
                assert max(sizes) - min(sizes) <= 1
        sequences.append(chosen)
    assert sequences[0] == sequences[1]


@pytest.mark.parametrize(
    "goal,score",
    [
        (-1, 0.5),
        (True, 0.5),
        (2, 0.5),
        (0, math.nan),
        (0, math.inf),
        (0, -0.1),
        (0, 1.1),
        (0, True),
    ],
)
def test_invalid_feedback_cannot_change_history(goal: int, score: float) -> None:
    selector = CompetenceSelector(2, 2, 0.2, 2, 11)
    with pytest.raises(ValueError):
        selector.record(goal, score)
    assert all(not h for h in selector.histories)
