from d4x.episode_progress import bound, episode, fit, gains


def test_episode_fit_and_certificate() -> None:
    a, events = episode(29900)
    assert episode(29900) == (a, events)
    assert len(a) == 7 and all(0 <= x <= 1 for row in a for x in row)
    delta = fit([a])
    old, new = gains(a, delta)
    assert new <= old
    assert bound([0.0, 0.0], 0.0) == 0.0
    assert bound([1.0, 1.0], 4.0) < 1.0
