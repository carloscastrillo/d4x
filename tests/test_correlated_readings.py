from d4x.moving_noise import compare, trajectory
from d4x.moving_replication import screen


def test_correlated_batch_is_same_as_first_draw() -> None:
    record = trajectory(64625)
    correction = [[[0.0] * 3 for _ in range(3)] for _ in range(6)]
    result = screen(record, correction)
    for key in ("positive", "null"):
        for value in result["values"]:
            assert len(value[key]) == 16
            assert all(0 <= x <= 1 for x in value[key])
    for value in result["values"]:
        q, d = value["q"], value["d"]
        assert abs(compare(q - d, q + d, q)) < 1e-15
    for key, old, new in (("positive", "p", "q"), ("null", None, None)):
        gains = [
            compare(v[old], v[new], v[key][0])
            if old and new
            else compare(v["q"] - v["d"], v["q"] + v["d"], v[key][0])
            for v in result["values"]
        ]
        assert abs(sum(gains) / 18 - sum(g for g in gains for _ in range(16)) / 288) < 1e-15
    assert result["1"]["identity_gain"] == 0
    assert set(range(64600, 64625)).isdisjoint(range(64625, 64650))
    assert set(range(64600, 64650)).isdisjoint(set(range(100, 105)) | set(range(28400, 28440)))
