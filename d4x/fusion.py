"""Compose causal sensor frames without hiding capture age or missing readings."""

from collections.abc import Mapping
from dataclasses import asdict, dataclass, replace
from typing import Any, Literal

from d4x.observations import Channel, Frame, nonnegative_integer

State = Literal["unseen", "missing", "partial", "stale", "fresh"]


@dataclass(frozen=True)
class Age:
    name: str
    age_ns: int | None
    state: State


@dataclass(frozen=True)
class Aligned:
    frame: Frame
    ages: tuple[Age, ...]
    capture_skew_ns: int | None

    def to_dict(self) -> dict[str, Any]:
        return {
            "packet": self.frame.to_dict(),
            "ages": [asdict(age) for age in self.ages],
            "capture_skew_ns": self.capture_skew_ns,
        }


def signature(channel: Channel) -> tuple[str, str, int, str | None]:
    return channel.unit, channel.frame_id, len(channel.values), channel.calibration_id


class Synchronizer:
    """Keep one latest capture per declared channel in one episode clock."""

    def __init__(
        self, episode_id: str, templates: tuple[Channel, ...], max_age_ns: Mapping[str, int]
    ) -> None:
        Frame(episode_id, 0, max((c.time_ns for c in templates), default=0), templates)
        self._expected = {channel.name: channel for channel in templates}
        if set(max_age_ns) != set(self._expected):
            raise ValueError("Freshness budgets must match expected channels exactly")
        for value in max_age_ns.values():
            nonnegative_integer(value, "Freshness budget")
        self.episode_id = episode_id
        self._budgets = dict(max_age_ns)
        self._latest: dict[str, Channel] = {}
        self._input_sequence = self._input_time = self._tick = -1
        self._output_sequence = 0

    @property
    def buffered_channels(self) -> int:
        return len(self._latest)

    def push(self, frame: Frame) -> tuple[str, ...]:
        """Validate the whole packet before updating; report ignored old captures."""
        if frame.episode_id != self.episode_id:
            raise ValueError("Use a new synchronizer for a new episode/clock")
        if frame.sequence <= self._input_sequence or frame.time_ns < self._input_time:
            raise ValueError("Packet sequence must increase and assembly time cannot regress")
        pending, ignored = {}, []
        for channel in frame.channels:
            expected = self._expected.get(channel.name)
            if expected is None or signature(channel) != signature(expected):
                raise ValueError("Unexpected channel or changed shape/unit/frame/calibration")
            previous = self._latest.get(channel.name)
            if previous is not None:
                if channel.time_ns < previous.time_ns:
                    ignored.append(channel.name)
                    continue
                if channel.time_ns == previous.time_ns and channel != previous:
                    raise ValueError("Conflicting readings at the same capture time")
            pending[channel.name] = channel
        self._latest.update(pending)
        self._input_sequence, self._input_time = frame.sequence, frame.time_ns
        return tuple(ignored)

    def sample(self, time_ns: int) -> Aligned:
        """Emit current causal holds with explicit freshness and missing masks."""
        nonnegative_integer(time_ns, "Fusion tick")
        if time_ns < max(self._tick, self._input_time):
            raise ValueError("Cannot sample before the prior tick or latest ingested packet")
        channels, ages, valid_times = [], [], []
        for name, template in self._expected.items():
            captured = self._latest.get(name)
            if captured is None:
                channel = replace(
                    template, time_ns=0, values=(None,) * len(template.values), confidence=None
                )
                age = Age(name, None, "unseen")
            else:
                elapsed = time_ns - captured.time_ns
                if elapsed > self._budgets[name]:
                    channel = replace(
                        captured, values=(None,) * len(captured.values), confidence=None
                    )
                    state: State = "stale"
                else:
                    channel = captured
                    state = (
                        "fresh"
                        if all(channel.valid)
                        else "partial"
                        if any(channel.valid)
                        else "missing"
                    )
                age = Age(name, elapsed, state)
            if any(channel.valid):
                valid_times.append(channel.time_ns)
            channels.append(channel)
            ages.append(age)
        frame = Frame(self.episode_id, self._output_sequence, time_ns, tuple(channels))
        self._tick, self._output_sequence = time_ns, self._output_sequence + 1
        skew = max(valid_times) - min(valid_times) if valid_times else None
        return Aligned(frame, tuple(ages), skew)
