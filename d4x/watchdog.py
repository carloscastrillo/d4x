"""Deterministic reference only; not an independent hardware safety controller."""

from __future__ import annotations

import json
import math
from pathlib import Path


class Watchdog:
    def __init__(self) -> None:
        self.latched = True
        self.last_time = 0
        self.last_heartbeat_time = 0
        self.counter = -1
        self.rearmed_at = -1

    def tick(
        self,
        time_ms: int,
        heartbeat: int | None,
        command: tuple[float, float] | None = None,
        *,
        emergency: bool = False,
        rearm: bool = False,
    ) -> tuple[float, float]:
        zero = (0.0, 0.0)
        if type(time_ms) is not int or time_ms < self.last_time:
            self.latched = True
            return zero
        self.last_time = time_ms
        expired = self.counter >= 0 and time_ms - self.last_heartbeat_time >= 100
        fresh = type(heartbeat) is int and heartbeat >= 0 and heartbeat > self.counter
        if fresh:
            assert heartbeat is not None
            self.counter = heartbeat
            self.last_heartbeat_time = time_ms
        valid = (
            isinstance(command, tuple)
            and len(command) == 2
            and all(
                type(value) in (int, float) and math.isfinite(value) and -1 <= value <= 1
                for value in command
            )
        )
        if emergency or (command is not None and not valid) or expired:
            self.latched = True
            return zero
        if self.latched:
            if rearm and fresh and valid:
                self.latched = False
                self.rearmed_at = time_ms
            return zero
        return command if valid and command is not None and time_ms > self.rearmed_at else zero


def scenarios() -> dict[str, list[dict[str, object]]]:
    cases: dict[str, list[tuple[int, int | None, tuple[float, float] | None, bool, bool]]] = {
        "boot_and_rearm": [
            (0, None, None, False, False),
            (1, 0, (0.5, 0.5), False, True),
            (2, 1, (0.5, 0.5), False, False),
        ],
        "emergency": [
            (0, 0, (0.5, 0.5), False, True),
            (1, 1, (0.5, 0.5), True, True),
            (2, 2, (0.5, 0.5), False, False),
            (3, 3, (0.5, 0.5), False, True),
            (4, 4, (0.5, 0.5), False, False),
        ],
        "invalid": [(0, 0, (0.5, 0.5), False, True), (1, 1, (2.0, 0.0), False, True)],
        "missing": [
            (0, 0, (0.5, 0.5), False, True),
            (99, None, (0.5, 0.5), False, False),
            (100, None, (0.5, 0.5), False, True),
        ],
        "frozen": [
            (0, 0, (0.5, 0.5), False, True),
            (99, 0, (0.5, 0.5), False, False),
            (100, 0, (0.5, 0.5), False, True),
        ],
        "clock_regression": [(10, 0, (0.5, 0.5), False, True), (9, 1, (0.5, 0.5), False, True)],
    }
    result: dict[str, list[dict[str, object]]] = {}
    for name, ticks in cases.items():
        watchdog = Watchdog()
        rows: list[dict[str, object]] = []
        for time_ms, heartbeat, command, emergency, rearm in ticks:
            output = watchdog.tick(time_ms, heartbeat, command, emergency=emergency, rearm=rearm)
            rows.append(
                {
                    "time_ms": time_ms,
                    "heartbeat": heartbeat,
                    "command": command,
                    "emergency": emergency,
                    "rearm": rearm,
                    "output": output,
                    "latched": watchdog.latched,
                }
            )
        result[name] = rows
    return result


def write_trace(path: Path) -> None:
    path.write_text(
        json.dumps(scenarios(), sort_keys=True, separators=(",", ":")) + "\n",
        encoding="utf-8",
        newline="\n",
    )


if __name__ == "__main__":
    import sys

    write_trace(Path(sys.argv[1]))
