from d4x.moving_noise import compare, trajectory
from d4x.moving_replication import screen


def test_replication_nested_support_and_causality() -> None:
    record = trajectory(63825)
    correction = [[[0.0] * 3 for _ in range(3)] for _ in range(6)]
    result = screen(record, correction)
    assert len(result["values"]) == 18
    for value in result["values"]:
        q, d = value["q"], value["d"]
        assert len(value["positive"]) == len(value["null"]) == 16
        assert all(0 <= x <= 1 for x in value["positive"] + value["null"])
        assert abs(compare(q - d, q + d, q)) < 1e-15
    first = result["values"][0]
    assert (
        abs(
            result["1"]["gain"]
            - sum(compare(v["p"], v["q"], v["positive"][0]) for v in result["values"]) / 18
        )
        < 1e-15
    )
    assert result["1"]["identity_gain"] == result["16"]["identity_gain"] == 0
    record["clean_m"][1] = (0.0, 0.0, 0.0)
    assert screen(record, correction)["values"][0]["q"] == first["q"]
    assert set(range(63800, 63825)).isdisjoint(range(63825, 63850))
    assert set(range(63800, 63850)).isdisjoint(set(range(100, 105)) | set(range(28400, 28440)))
