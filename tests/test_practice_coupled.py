from d4x.competence import CompetenceSelector
from d4x.practice_coupled import select


def test_coupled_warmup_zero_weights_and_diversion() -> None:
    selector = CompetenceSelector(2, 2, 0.2, 0, 11)
    for index in range(8):
        goal, row = select(selector, "progress", 11, index)
        control, _ = select(selector, "uniform", 11, index)
        assert goal == control and row["warmup"] and not row["diverted"]
        selector.record(goal, 0.5)
    for index in range(8, 50):
        goal, row = select(selector, "progress", 11, index)
        control, _ = select(selector, "uniform", 11, index)
        assert goal == control and not row["weighted"]
    selector.histories[0].clear()
    for score in (0, 0, 1, 1):
        selector.record(0, score)
    assert any(select(selector, "progress", 11, index)[1]["diverted"] for index in range(50, 100))
