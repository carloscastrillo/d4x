"""Paired logical-time guard dropout study on frozen progress memories."""

import argparse
import hashlib
import io
import json
import socket
from pathlib import Path
from typing import Any

from d4x.experiment import write_json
from d4x.preventive_advance import guard_observation
from d4x.reaching import load_protocol, train
from d4x.sim import Action, Config, GroundEnv, Observation, Step
from d4x.supervised_reaching import attempt


class Fault:
    """Inject fixed sample faults and record post-route physical outcomes."""

    def __init__(self, mode: str) -> None:
        self.mode = mode
        self.tick = 0
        self.held: Observation | None = None
        self.kind = "clean"
        self.counts = dict.fromkeys(
            (
                "window",
                "missing",
                "held_valid",
                "held_stale",
                "invalid_positive",
                "contact_forward",
                "contact_reverse",
                "contact_zero",
            ),
            0,
        )

    def guard(self, observation: Observation, action: Action) -> Action:
        now = self.tick / 20
        sample = Observation(now, observation.ranges_m, observation.energy_fraction)
        window = 6 <= self.tick < 12 or 20 <= self.tick < 26
        self.kind = "clean"
        if window and self.mode != "clean":
            self.counts["window"] += 1
            if self.mode == "absent":
                sample = None  # type: ignore[assignment]
                self.kind = "missing"
            else:
                sample = self.held  # type: ignore[assignment]
                assert sample is not None
                self.kind = "held_valid" if now <= sample.time_s + 0.1 else "held_stale"
            self.counts[self.kind] += 1
        else:
            self.held = sample
        self.tick += 1
        return guard_observation(sample, action, now)

    def record(self, tick: int, step: Step) -> None:
        assert tick == self.tick - 1
        center = sum(step.executed)
        if self.kind in ("missing", "held_stale") and center > 0:
            self.counts["invalid_positive"] += 1
        if step.collision:
            direction = "forward" if center > 0 else "reverse" if center < 0 else "zero"
            self.counts[f"contact_{direction}"] += 1


def summarize(rows: list[dict[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for mode in ("clean", "absent", "held"):
        selected = [r for r in rows if r["mode"] == mode]
        eligible = [r for r in selected if not r["initially_achieved"]]
        keys = (
            "window",
            "missing",
            "held_valid",
            "held_stale",
            "invalid_positive",
            "contact_forward",
            "contact_reverse",
            "contact_zero",
            "interventions",
        )
        totals = {key: sum(r[key] for r in selected) for key in keys}
        totals.update(
            episodes=len(selected),
            eligible=len(eligible),
            success=sum(r["success"] for r in eligible),
            contact_episodes=sum(r["contacts"] > 0 for r in selected),
            unexpected_stop=sum(r["unexpected_stop"] for r in selected),
            zero_failed=sum(r["zero_failed"] for r in selected),
            hold_motion=sum(r["hold_distance_m"] > 0 for r in selected),
        )
        totals["contact_episode_direction"] = {
            d: sum(r[f"contact_{d}"] > 0 for r in selected) for d in ("forward", "reverse", "zero")
        }
        totals["per_seed"] = {
            str(seed): {
                "eligible": sum(not r["initially_achieved"] for r in selected if r["seed"] == seed),
                "success": sum(r["success"] for r in selected if r["seed"] == seed),
                "contact_episodes": sum(r["contacts"] > 0 for r in selected if r["seed"] == seed),
            }
            for seed in sorted({r["seed"] for r in selected})
        }
        result[mode] = totals
    clean = result["clean"]
    pairs = {(r["seed"], r["scene"], r["goal"], r["mode"]): r for r in rows}
    for mode in ("absent", "held"):
        current = result[mode]
        current["success_loss_pp"] = 100 * (
            clean["success"] / clean["eligible"] - current["success"] / current["eligible"]
        )
        current["matched"] = {
            f"{metric}_{before}_{after}": sum(
                bool(pairs[seed, scene, goal, "clean"][metric]) == before
                and bool(pairs[seed, scene, goal, mode][metric]) == after
                for seed, scene, goal, arm in pairs
                if arm == "clean"
            )
            for metric in ("success", "contacts")
            for before in (False, True)
            for after in (False, True)
        }
        current["gate"] = (
            current["invalid_positive"]
            == current["unexpected_stop"]
            == current["zero_failed"]
            == current["hold_motion"]
            == 0
            and current["success_loss_pp"] <= 5
            and current["contact_episodes"] <= clean["contact_episodes"]
        )
    return result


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
        for scene in range(65500, 65520):
            for index, goal in enumerate(goals):
                env = GroundEnv(Config(dt_s=0.05, max_steps=44))
                obs = env.reset(seed=scene)
                parameters = models[seed].query(
                    [v / env.config.range_m for v in obs.ranges_m], goal
                )

                def policy(observation: Observation, p: Action = parameters) -> Action:
                    return p

                for mode in ("clean", "absent", "held"):
                    fault = Fault(mode)
                    result = attempt(
                        scene,
                        goal,
                        policy,
                        guard=fault.guard,
                        on_step=fault.record,
                    )
                    rows.append(
                        {
                            "seed": seed,
                            "scene": scene,
                            "goal": index,
                            "mode": mode,
                            **result,
                            **fault.counts,
                        }
                    )
    report = {"model_hashes": hashes, "arms": summarize(rows)}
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
    print(json.dumps(run(args.output)["arms"], sort_keys=True))
