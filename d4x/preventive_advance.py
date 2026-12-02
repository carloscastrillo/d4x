"""Compare a fixed range guard with the original supervised reaching route."""

import argparse
import hashlib
import io
import json
import math
import socket
from pathlib import Path
from typing import Any

from d4x.experiment import write_json
from d4x.reaching import load_protocol, train
from d4x.sim import Action, Config, GroundEnv, Observation
from d4x.supervised_reaching import attempt


def guard(observation: Observation, action: Action) -> Action:
    """Cancel positive center velocity near any measured surface."""
    velocity = (action[0] + action[1]) / 2
    if velocity > 0 and min(observation.ranges_m) <= 0.18:
        return (action[0] - velocity, action[1] - velocity)
    return action


def guard_observation(observation: object, action: Action, now_s: object) -> Action:
    """Guard a sample using independent logical seconds and an inclusive 0.1 s age bound.

    Compare against timestamp + 0.1 in Python floating-point arithmetic; callers
    must supply both times on the same logical clock, independently of delivery.
    """

    def finite_nonnegative(value: object) -> bool:
        if type(value) not in (int, float):
            return False
        try:
            return math.isfinite(value) and value >= 0  # type: ignore[arg-type, operator]
        except OverflowError:
            return False

    valid = (
        isinstance(observation, Observation)
        and finite_nonnegative(now_s)
        and finite_nonnegative(observation.time_s)
        and isinstance(observation.ranges_m, tuple)
        and len(observation.ranges_m) == 3
        and all(finite_nonnegative(value) for value in observation.ranges_m)
    )
    if valid:
        assert isinstance(observation, Observation)
        assert isinstance(now_s, (int, float))
        if observation.time_s <= now_s <= observation.time_s + 0.1:
            return guard(observation, action)
    if action[0] + action[1] > 0:
        turn = (action[0] - action[1]) / 2
        return (turn, -turn)
    return action


def run(output: Path) -> dict[str, Any]:
    protocol, goals = load_protocol(
        Path("experiments/reaching.toml"), Path("experiments/session-06-goals/goals.json")
    )
    output.mkdir(parents=True, exist_ok=False)
    expected = json.loads(Path("experiments/session-08-reaching/manifest.json").read_text())[
        "artifacts_sha256"
    ]
    models = {}
    hashes = {}
    for seed in protocol["seeds"]:
        memory, _ = train(protocol, goals, seed, "progress", io.StringIO())
        path = output / f"model-progress-{seed}.json"
        write_json(path, memory.export())
        hashes[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
        if hashes[path.name] != expected[path.name]:
            raise RuntimeError(f"Frozen model mismatch: {path.name}")
        models[seed] = memory
    rows = []
    for seed in protocol["seeds"]:
        for scene in range(65100, 65120):
            for index, goal in enumerate(goals):
                env = GroundEnv(Config(dt_s=0.05, max_steps=44))
                obs = env.reset(seed=scene)
                parameters = models[seed].query(
                    [v / env.config.range_m for v in obs.ranges_m], goal
                )

                def policy(observation: Observation, p: Action = parameters) -> Action:
                    return p

                for name in ("baseline", "guarded"):
                    result = attempt(
                        scene,
                        goal,
                        policy,
                        guard=guard if name == "guarded" else None,
                    )
                    rows.append(
                        {"seed": seed, "scene": scene, "goal": index, "arm": name, **result}
                    )
    summaries: dict[str, dict[str, dict[str, int]]] = {}
    for name in ("baseline", "guarded"):
        summaries[name] = {}
        for seed in protocol["seeds"]:
            selected = [r for r in rows if r["arm"] == name and r["seed"] == seed]
            eligible = [r for r in selected if not r["initially_achieved"]]
            summaries[name][str(seed)] = {
                "episodes": len(selected),
                "eligible": len(eligible),
                "excluded": len(selected) - len(eligible),
                "success": sum(r["success"] for r in eligible),
                "contacts": sum(r["contacts"] for r in selected),
                "contact_episodes": sum(r["contacts"] > 0 for r in selected),
                "interventions": sum(r.get("interventions", 0) for r in selected),
                "intervened_episodes": sum(r.get("interventions", 0) > 0 for r in selected),
                "zero_failed": sum(r["zero_failed"] for r in selected),
                "unexpected_stop": sum(r["unexpected_stop"] for r in selected),
                "hold_motion": sum(r["hold_distance_m"] > 0 for r in selected),
            }
    pairs = []
    for scene in range(65100, 65120):
        scene_rows = [r for r in rows if r["scene"] == scene]
        pair: dict[str, Any] = {"scene": scene}
        for name in ("baseline", "guarded"):
            chosen = [r for r in scene_rows if r["arm"] == name]
            pair[name] = {
                "contact_episodes": sum(r["contacts"] > 0 for r in chosen),
                "success": sum(r["success"] for r in chosen),
                "intervened_episodes": sum(r.get("interventions", 0) > 0 for r in chosen),
            }
        pairs.append(pair)
    totals = {
        name: {
            key: sum(s[key] for s in summaries[name].values())
            for key in next(iter(summaries[name].values()))
        }
        for name in summaries
    }
    baseline, guarded = totals["baseline"], totals["guarded"]
    reduction = (
        (baseline["contact_episodes"] - guarded["contact_episodes"]) / baseline["contact_episodes"]
        if baseline["contact_episodes"]
        else None
    )
    loss = baseline["success"] / baseline["eligible"] - guarded["success"] / guarded["eligible"]
    gate = (
        reduction is not None
        and reduction >= 0.30
        and loss <= 0.02
        and all(
            t[k] == 0
            for t in totals.values()
            for k in ("zero_failed", "unexpected_stop", "hold_motion")
        )
    )
    report = {
        "model_hashes": hashes,
        "summaries": summaries,
        "totals": totals,
        "paired_scenes": pairs,
        "contact_reduction": reduction,
        "success_loss_points": loss * 100,
        "gate": gate,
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
    socket.socket.connect = deny  # type: ignore[method-assign]
    socket.socket.connect_ex = deny  # type: ignore[method-assign]
    socket.socket = deny  # type: ignore[misc, assignment]
    socket.getaddrinfo = deny
    print(json.dumps(run(args.output)["totals"], sort_keys=True))
