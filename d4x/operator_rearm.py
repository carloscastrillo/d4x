"""Deterministic simulated operator channel; not an IPC or hardware safety boundary."""

from dataclasses import dataclass

from d4x.watchdog import Watchdog

ZERO = (0.0, 0.0)


@dataclass(frozen=True)
class Command:
    session: int
    generation: int
    sequence: int
    created: int
    value: tuple[float, float]
    provenance: str = "policy"


class Supervisor:
    def __init__(self, session: int) -> None:
        self.session = session
        self.watchdog = Watchdog()
        self.generation = 0
        self.sequence = -1
        self.operator_token = -1
        self.held = ZERO
        self.rearmed_at = -1
        self.counter = -1
        self.heartbeat_sequence = -1

    def step(
        self,
        now: int,
        *,
        command: Command | None = None,
        operator_token: int | None = None,
        operator_session: int | None = None,
        heartbeat: tuple[int, int, int] | None = None,
        emergency: bool = False,
    ) -> tuple[float, float]:
        # Evaluate faults before accepting either channel, including timeout.
        regressed = now < self.watchdog.last_time
        was_latched = self.watchdog.latched
        output = self.watchdog.tick(now, None, self.held, emergency=emergency)
        if self.watchdog.latched:
            self.held = ZERO
            if not was_latched or emergency or regressed:
                return ZERO
        if emergency or regressed:
            return ZERO
        if operator_token is not None:
            if (
                self.watchdog.latched
                and operator_session == self.session
                and type(operator_token) is int
                and operator_token > self.operator_token
                and heartbeat is not None
                and heartbeat[0] == self.session
                and type(heartbeat[1]) is int
                and heartbeat[1] > self.heartbeat_sequence
                and type(heartbeat[2]) is int
                and 0 <= now - heartbeat[2] <= 10
            ):
                self.operator_token = operator_token
                self.heartbeat_sequence = heartbeat[1]
                self.counter += 1
                self.watchdog.tick(now, self.counter, ZERO)
                self.counter += 1
                self.watchdog.tick(now, self.counter, ZERO, rearm=True)
                if not self.watchdog.latched:
                    self.generation += 1
                    self.sequence = -1
                    self.rearmed_at = now
            return ZERO if self.watchdog.latched else self.held
        if command is not None and not self.watchdog.latched:
            valid_value = (
                isinstance(command.value, tuple)
                and len(command.value) == 2
                and all(type(v) in (int, float) and -1 <= v <= 1 for v in command.value)
            )
            if (
                command.provenance == "policy"
                and command.session == self.session
                and command.generation == self.generation
                and type(command.sequence) is int
                and command.sequence > self.sequence
                and type(command.created) is int
                and self.rearmed_at < command.created <= now
                and now - command.created <= 10
                and valid_value
            ):
                self.sequence = command.sequence
                self.counter += 1
                self.held = command.value
                output = self.watchdog.tick(now, self.counter, self.held)
        return output
