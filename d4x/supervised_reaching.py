"""Evaluate frozen reaching policies through the logical operator supervisor."""

import argparse
import hashlib
import io
import json
import random
import socket
from collections.abc import Callable
from pathlib import Path
from typing import Any

from d4x.experiment import write_json
from d4x.operator_rearm import ZERO, Command, Supervisor
from d4x.policies import RandomPolicy, heuristic
from d4x.reaching import InverseMemory, error, load_protocol, train
from d4x.sim import Action, Config, GroundEnv, Observation, Step


class Route:
    """Deliver commands only while the simulated emitter is live."""

    def __init__(self) -> None:
        self.supervisor = Supervisor(1)
        self.sequence = 0
        self.live = True
        self.supervisor.step(0, operator_token=0, operator_session=1, heartbeat=(1, 0, 0))

    def tick(self, now: int, value: Action) -> Action:
        command = None
        if self.live:
            command = Command(1, self.supervisor.generation, self.sequence, now, value)
            self.sequence += 1
        return self.supervisor.step(now, command=command)


def attempt(
    scene: int,
    goal: list[float],
    policy: Callable[[Observation], Action],
    *,
    guard: Callable[[Observation, Action], Action] | None = None,
    on_step: Callable[[int, Step], None] | None = None,
) -> dict[str, Any]:
    env = GroundEnv(Config(dt_s=0.05, max_steps=44))
    observation = env.reset(seed=scene)
    initial = error([v / env.config.range_m for v in observation.ranges_m], goal)
    route = Route()
    contacts = 0
    energy = 0.0
    distance = 0.0
    hold_distance = 0.0
    reached = False
    departed = False
    zero_failed = False
    unexpected_stop = False
    hold_ticks = 0
    action = ZERO
    interventions = 0
    final_error = initial
    for tick in range(44):
        if tick % 2 == 0:
            final_error = error([v / env.config.range_m for v in observation.ranges_m], goal)
            if not reached and final_error <= 0.1 and tick > 0:
                reached = True
            if reached:
                departed |= final_error > 0.1
                action = ZERO
            elif tick >= 40 or initial <= 0.1:
                break
            else:
                action = policy(observation)
        if reached and hold_ticks == 4:
            break
        proposal = guard(observation, action) if guard is not None else action
        interventions += proposal != action
        applied = route.tick(1 + 50 * tick, proposal)
        unexpected_stop |= route.supervisor.watchdog.latched
        zero_failed |= reached and applied != ZERO
        step = env.step(applied)
        if on_step is not None:
            on_step(tick, step)
        observation = step.observation
        contacts += int(step.collision)
        energy += step.energy_used_j
        distance += step.distance_m
        if reached:
            hold_ticks += 1
            hold_distance += step.distance_m
        if env.done:
            break
    final_error = error([v / env.config.range_m for v in observation.ranges_m], goal)
    departed |= reached and final_error > 0.1
    result = {
        "initially_achieved": initial <= 0.1,
        "success": bool(
            initial > 0.1
            and reached
            and hold_ticks == 4
            and not departed
            and not contacts
            and not zero_failed
            and not unexpected_stop
            and hold_distance == 0
        ),
        "reached": reached,
        "departed": departed,
        "initial_error": initial,
        "final_error": final_error,
        "contacts": contacts,
        "energy_j": energy,
        "distance_m": distance,
        "hold_distance_m": hold_distance,
        "hold_ticks": hold_ticks,
        "zero_failed": zero_failed,
        "unexpected_stop": unexpected_stop,
        "ticks": env.steps,
    }
    if guard is not None:
        result["interventions"] = interventions
    return result


def run(output: Path) -> dict[str, Any]:
    protocol, goals = load_protocol(
        Path("experiments/reaching.toml"), Path("experiments/session-06-goals/goals.json")
    )
    output.mkdir(parents=True, exist_ok=False)
    expected = json.loads(Path("experiments/session-08-reaching/manifest.json").read_text())[
        "artifacts_sha256"
    ]
    models: dict[tuple[str, int], InverseMemory] = {}
    hashes = {}
    for seed in protocol["seeds"]:
        for name in ("progress", "uniform"):
            memory, _ = train(protocol, goals, seed, name, io.StringIO())
            models[name, seed] = memory
            path = output / f"model-{name}-{seed}.json"
            write_json(path, memory.export())
            hashes[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
            if hashes[path.name] != expected[path.name]:
                raise RuntimeError(f"Frozen model mismatch: {path.name}")
    rows = []
    for seed in protocol["seeds"]:
        for scene in range(65000, 65020):
            for index, goal in enumerate(goals):
                for name in ("untrained", "random", "heuristic", "progress", "uniform"):
                    rng = random.Random(f"d4x-reaching-evaluation-v1:{seed}:{scene}:{index}")
                    parameters = (rng.uniform(-1, 1), rng.uniform(-1, 1))
                    if name in ("progress", "uniform"):
                        env = GroundEnv(Config(dt_s=0.05, max_steps=44))
                        obs = env.reset(seed=scene)
                        parameters = models[name, seed].query(
                            [v / env.config.range_m for v in obs.ranges_m], goal
                        )
                    policy: Callable[[Observation], Action]
                    if name == "random":
                        policy = RandomPolicy(rng.randrange(2**32))
                    elif name == "heuristic":
                        policy = heuristic
                    else:

                        def policy(observation: Observation, p: Action = parameters) -> Action:
                            return p

                    rows.append(
                        {
                            "seed": seed,
                            "scene": scene,
                            "goal": index,
                            "policy": name,
                            **attempt(scene, goal, policy),
                        }
                    )
    summaries: dict[str, dict[str, dict[str, Any]]] = {}
    for name in ("untrained", "random", "heuristic", "progress", "uniform"):
        summaries[name] = {}
        for seed in protocol["seeds"]:
            selected = [r for r in rows if r["policy"] == name and r["seed"] == seed]
            eligible = [r for r in selected if not r["initially_achieved"]]
            summaries[name][str(seed)] = {
                "denominator": len(eligible),
                "excluded": len(selected) - len(eligible),
                "success": sum(r["success"] for r in eligible),
                "rate": sum(r["success"] for r in eligible) / len(eligible),
                "contacts": sum(r["contacts"] for r in selected),
                "contact_episodes": sum(r["contacts"] > 0 for r in selected),
                "no_first_hit": sum(not r["reached"] for r in eligible),
                "energy_j": sum(r["energy_j"] for r in selected),
                "hold_distance_m": sum(r["hold_distance_m"] for r in selected),
                "departed": sum(r["departed"] for r in selected),
                "zero_failed": sum(r["zero_failed"] for r in selected),
                "unexpected_stop": sum(r["unexpected_stop"] for r in selected),
            }
    means = {
        name: sum(s["rate"] for s in seeds.values()) / len(seeds)
        for name, seeds in summaries.items()
    }
    wins = sum(
        summaries["progress"][str(seed)]["rate"] > summaries["untrained"][str(seed)]["rate"]
        for seed in protocol["seeds"]
    )
    report = {
        "model_hashes": hashes,
        "summaries": summaries,
        "means": means,
        "wins": wins,
        "gate": wins >= 4
        and all(means["progress"] - means[n] >= 0.1 for n in ("untrained", "random", "heuristic")),
    }
    write_json(output / "episodes.json", rows)
    write_json(output / "report.json", report)
    return report


def deny(*args: Any, **kwargs: Any) -> Any:
    raise RuntimeError("Network disabled")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    socket.socket = deny  # type: ignore[misc, assignment]
    socket.getaddrinfo = deny
    print(json.dumps(run(args.output)["means"], sort_keys=True))
