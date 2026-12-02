"""Replay archived guarded contacts without changing the original control route."""

import argparse
import hashlib
import json
import math
import socket
from pathlib import Path
from typing import Any
from unittest.mock import patch

from d4x.experiment import write_json
from d4x.preventive_advance import deny, guard
from d4x.reaching import InverseMemory, load_protocol
from d4x.sim import Action, Config, GroundEnv, Observation, Step
from d4x.supervised_reaching import attempt


class TracedEnv(GroundEnv):
    """Record pre-step ideal rays and applied commands without changing dynamics."""

    trace: list[dict[str, Any]]

    def __init__(self, config: Config) -> None:
        super().__init__(config)
        self.trace = []

    def step(self, action: Action, *, emergency_stop: bool = False) -> Step:
        observation = self.observe()
        rays = tuple(self.range_at((i - 4) * math.pi / 16) for i in range(9))
        assert rays[::4] == observation.ranges_m
        row = {
            "tick": self.steps,
            "state": [self.x, self.y, self.theta],
            "obstacles": [[o.x, o.y, o.radius] for o in self.obstacles],
            "ranges3_m": observation.ranges_m,
            "ranges9_m": rays,
            "applied": action,
        }
        result = super().step(action, emergency_stop=emergency_stop)
        row["collision"] = result.collision
        self.trace.append(row)
        return result


def load_models(archive: Path, expected: dict[str, str]) -> dict[int, InverseMemory]:
    models = {}
    for seed in (11, 22, 33, 44, 55):
        name = f"model-progress-{seed}.json"
        data = (archive / name).read_bytes()
        if hashlib.sha256(data).hexdigest() != expected[name]:
            raise ValueError(f"Archived model hash mismatch: {name}")
        model = json.loads(data)
        memory = InverseMemory(model["capacity"])
        for key, command in zip(
            model["initial_achieved_ranges"], model["executed_parameters"], strict=True
        ):
            memory.record(key[:3], key[3:], command)
        memory.freeze()
        if memory.export() != model:
            raise ValueError(f"Invalid model: {name}")
        models[seed] = memory
    return models


def run(archive: Path, output: Path) -> dict[str, Any]:
    expected = json.loads(
        Path("experiments/session-36-preventive-advance/verification.json").read_text()
    )["canonical_sha256"]
    data = (archive / "episodes.json").read_bytes()
    if hashlib.sha256(data).hexdigest() != expected["episodes.json"]:
        raise ValueError("Archived episode hash mismatch")
    rows = [r for r in json.loads(data) if r["arm"] == "guarded"]
    models = load_models(archive, expected)
    _, goals = load_protocol(
        Path("experiments/reaching.toml"), Path("experiments/session-06-goals/goals.json")
    )
    commands = {}
    for row in rows:
        key = (row["seed"], row["scene"], row["goal"])
        env = GroundEnv(Config(dt_s=0.05, max_steps=44))
        obs = env.reset(seed=row["scene"])
        commands[key] = models[row["seed"]].query(
            [v / env.config.range_m for v in obs.ranges_m], goals[row["goal"]]
        )
    contacts = [r for r in rows if r["contacts"] > 0]
    if len(contacts) != 13:
        raise ValueError("Expected exactly 13 archived contacts")
    records = []
    for case in contacts:
        key = (case["seed"], case["scene"], case["goal"])
        command = commands[key]
        candidates = [
            r
            for r in rows
            if r["seed"] == case["seed"] and r["scene"] == case["scene"] and not r["contacts"]
        ]
        control = min(
            candidates,
            key=lambda r: (
                math.dist(command, commands[(r["seed"], r["scene"], r["goal"])]),
                r["goal"],
            ),
        )
        pair = []
        for row in (case, control):
            selected = commands[(row["seed"], row["scene"], row["goal"])]
            environments: list[TracedEnv] = []

            def factory(config: Config, captured: list[TracedEnv] = environments) -> TracedEnv:
                env = TracedEnv(config)
                captured.append(env)
                return env

            def policy(observation: Observation, command: Action = selected) -> Action:
                return command

            proposals: list[Action] = []

            def observed_guard(
                observation: Observation, action: Action, captured: list[Action] = proposals
            ) -> Action:
                captured.append(action)
                return guard(observation, action)

            with patch("d4x.supervised_reaching.GroundEnv", factory):
                result = attempt(row["scene"], goals[row["goal"]], policy, guard=observed_guard)
            archived = {k: v for k, v in row.items() if k not in ("seed", "scene", "goal", "arm")}
            if result != archived:
                raise ValueError(f"Replay mismatch: {row['seed']}, {row['scene']}, {row['goal']}")
            trace = environments[0].trace
            for entry, proposal in zip(trace, proposals, strict=True):
                entry["proposal"] = proposal
            pair.append(
                {"goal": row["goal"], "command": selected, "result": result, "trace": trace}
            )
        first = next(t["tick"] for t in pair[0]["trace"] if t["collision"])
        for item in pair:
            index = min(first, len(item["trace"]) - 1)
            item["comparison_tick"] = index
            item["short_control"] = index != first
        records.append(
            {
                "seed": case["seed"],
                "scene": case["scene"],
                "command_distance": math.dist(command, pair[1]["command"]),
                "first_contact_tick": first,
                "contact": pair[0],
                "control": pair[1],
            }
        )
    output.mkdir(parents=True, exist_ok=False)
    write_json(output / "traces.json", records)
    return {"cases": len(records)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    socket.socket.connect = deny  # type: ignore[method-assign]
    socket.socket.connect_ex = deny  # type: ignore[method-assign]
    socket.socket = deny  # type: ignore[misc, assignment]
    socket.getaddrinfo = deny
    print(json.dumps(run(args.archive, args.output)))
