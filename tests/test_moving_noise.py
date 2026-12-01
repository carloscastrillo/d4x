import random

from d4x.moving_noise import compare, reading, screen, trajectory


def test_noise_is_bounded_and_symmetric() -> None:
    rng = random.Random(7)
    samples = [reading((0.03, 1, 2), rng) for _ in range(10000)]
    assert all(0 <= a <= 0.03 and 0.47 <= b <= 0.53 and c == 1 for a, b, c in samples)
    assert abs(sum(s[0] for s in samples) / len(samples) - 0.015) < 0.0003


def test_causality_and_equal_risk_control() -> None:
    record = trajectory(63025)
    correction = [[[0.0] * 3 for _ in range(3)] for _ in range(6)]
    result = screen(record, correction)
    record["observations"][1] = (0.0, 0.0, 0.0)
    changed = screen(record, correction)
    assert result["values"][0]["q"] == changed["values"][0]["q"]
    for v in result["values"]:
        q, d = v["q"], v["d"]
        assert 0 <= q - d <= q + d <= 1
        assert abs(compare(q - d, q + d, q)) < 1e-15
    assert all(v["identity_gain"] == 0 for v in result["values"])
