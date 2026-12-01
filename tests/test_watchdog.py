import math

from d4x.watchdog import Watchdog, scenarios


def test_frozen_scenarios() -> None:
    rows = scenarios()
    assert rows["boot_and_rearm"][0]["latched"] is True
    assert rows["boot_and_rearm"][1]["output"] == (0.0, 0.0)
    assert rows["boot_and_rearm"][2]["output"] == (0.5, 0.5)
    for name in ("invalid", "missing", "frozen", "clock_regression"):
        assert rows[name][-1]["latched"] is True
        assert rows[name][-1]["output"] == (0.0, 0.0)
    assert rows["missing"][-2]["output"] == (0.5, 0.5)
    assert rows["emergency"][1]["latched"] is True
    assert rows["emergency"][2]["latched"] is True
    assert rows["emergency"][3]["output"] == (0.0, 0.0)
    assert rows["emergency"][4]["output"] == (0.5, 0.5)


def test_nonfinite_and_stale_rearm() -> None:
    for value in (math.nan, math.inf, -math.inf, 10**1000):
        watchdog = Watchdog()
        watchdog.tick(0, 0, (0.5, 0.5), rearm=True)
        assert watchdog.tick(1, 1, (value, 0), rearm=True) == (0, 0)
        assert watchdog.latched
        watchdog.tick(2, 1, (0.5, 0.5), rearm=True)
        assert watchdog.latched


def test_same_tick_and_delayed_heartbeat() -> None:
    watchdog = Watchdog()
    watchdog.tick(0, 0, (0.5, 0.5), rearm=True)
    assert watchdog.tick(0, 1, (0.5, 0.5)) == (0, 0)
    assert watchdog.tick(100, 2, (0.5, 0.5), rearm=True) == (0, 0)
    assert watchdog.latched
    assert watchdog.tick(101, 3, (0.5, 0.5), rearm=True) == (0, 0)
    assert not watchdog.latched


def test_malformed_command_fails_safe() -> None:
    watchdog = Watchdog()
    watchdog.tick(0, 0, (0.5, 0.5), rearm=True)
    assert watchdog.tick(1, 1, 7) == (0, 0)  # type: ignore[arg-type]
    assert watchdog.latched
