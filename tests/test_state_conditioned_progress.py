from d4x.episode_progress import H
from d4x.state_conditioned_progress import bin_index, conditioned_loss, contrast, fit_bins


def test_bins_fallback_and_bound() -> None:
    assert [bin_index(x) for x in (0, 1 / 3, 2 / 3, 1)] == [0, 1, 2, 2]
    obs: list[tuple[float, ...]] = [(0.1, 0.4, 1.0)] * (H + 1)
    pooled = [[0.2, 0.2, 0.2] for _ in range(H)]
    delta, counts = fit_bins([obs] * 20, pooled)
    assert counts[0] == [[20, 0, 0], [0, 20, 0], [0, 0, 20]]
    assert delta[0][0] == [0, 0.2, 0.2]
    assert conditioned_loss(obs, delta) == 0
    assert contrast([0.0, 0.0], 0)["lower_bound"] == 0
    assert contrast([1.0, 1.0], 4)["lower_bound"] < 1
