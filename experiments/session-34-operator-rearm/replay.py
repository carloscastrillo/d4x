import json
import socket
import sys
from pathlib import Path

from d4x.operator_rearm import ZERO, Command, Supervisor

MOVE = (0.5, 0.5)


def replay() -> dict[str, list[float]]:
    s = Supervisor(1)
    results = {}

    def check(name: str, expected: tuple[float, float], actual: tuple[float, float]) -> None:
        assert actual == expected, (name, actual, expected)
        results[name] = list(actual)

    check("boot", ZERO, s.step(0))
    check("forged_rearm", ZERO, s.step(1, command=Command(1, 0, 0, 1, MOVE, "operator")))
    check("operator_without_heartbeat", ZERO, s.step(1, operator_token=0, operator_session=1))
    check("rearm", ZERO, s.step(2, operator_token=0, operator_session=1, heartbeat=(1, 0, 2)))
    check("live", MOVE, s.step(3, command=Command(1, 1, 1, 3, MOVE)))
    check("duplicate_changed_payload", MOVE, s.step(4, command=Command(1, 1, 1, 4, (-1, -1))))
    check("99ms", MOVE, s.step(102))
    check(
        "expiry_fault_first",
        ZERO,
        s.step(103, operator_token=1, operator_session=1, heartbeat=(1, 1, 103)),
    )
    check("no_policy_rearm", ZERO, s.step(104, command=Command(1, 1, 2, 104, MOVE)))
    check(
        "rearm_again",
        ZERO,
        s.step(105, operator_token=1, operator_session=1, heartbeat=(1, 1, 105)),
    )
    check("queued_pre_fault", ZERO, s.step(106, command=Command(1, 1, 2, 3, MOVE)))
    check("queued_pre_rearm", ZERO, s.step(106, command=Command(1, 2, 2, 105, MOVE)))
    check("wrong_provenance", ZERO, s.step(106, command=Command(1, 2, 2, 106, MOVE, "operator")))
    check("age_11", ZERO, s.step(117, command=Command(1, 2, 2, 106, MOVE)))
    check("age_10", MOVE, s.step(117, command=Command(1, 2, 2, 107, MOVE)))
    check("emergency", ZERO, s.step(118, emergency=True))
    check(
        "duplicate_token",
        ZERO,
        s.step(119, operator_token=1, operator_session=1, heartbeat=(1, 2, 119)),
    )
    check(
        "new_token", ZERO, s.step(120, operator_token=2, operator_session=1, heartbeat=(1, 2, 120))
    )
    check("post_rearm", MOVE, s.step(121, command=Command(1, 3, 3, 121, MOVE)))
    s = Supervisor(2)
    check("restart", ZERO, s.step(0))
    check(
        "old_operator_session",
        ZERO,
        s.step(1, operator_token=3, operator_session=1, heartbeat=(1, 3, 1)),
    )
    check(
        "restart_rearm", ZERO, s.step(2, operator_token=0, operator_session=2, heartbeat=(2, 0, 2))
    )
    check("old_session_valid_counter", ZERO, s.step(3, command=Command(1, 1, 99, 3, MOVE)))
    check("restart_fresh", MOVE, s.step(4, command=Command(2, 1, 0, 4, MOVE)))
    check("clock_regression", ZERO, s.step(3))
    return results


def deny(*args: object, **kwargs: object) -> None:
    raise RuntimeError("network denied")


if __name__ == "__main__":
    socket.socket = deny  # type: ignore[assignment]
    socket.getaddrinfo = deny  # type: ignore[assignment]
    with Path(sys.argv[1]).open("x", encoding="utf-8", newline="\r\n") as output:
        output.write(json.dumps(replay(), sort_keys=True, separators=(",", ":")) + "\n")
