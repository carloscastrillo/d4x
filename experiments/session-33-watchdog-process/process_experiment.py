"""Offline host-process experiment; no physical actuator or real-time guarantee."""

import json
import multiprocessing as mp
import queue
import sys
import time
from pathlib import Path

from d4x.watchdog import Watchdog

COMMAND = (0.5, 0.5)


def policy(instructions, messages, stalled):
    while True:
        instruction = instructions.get()
        if instruction == "exit":
            return
        if instruction == "stall":
            stalled.set()
            instructions.get()
            return
        messages.put(instruction)


def safety(messages, events, stalled):
    watchdog = Watchdog()
    started = time.monotonic()
    held = None
    last = None
    events.put(("boot", watchdog.tick(0, None), watchdog.latched, 0))
    while True:
        try:
            item = messages.get(timeout=0.005)
        except queue.Empty:
            item = None
        now = int((time.monotonic() - started) * 1000)
        if item == "stop":
            return
        if item is not None:
            name, heartbeat, rearm = item
            held = COMMAND
            output = watchdog.tick(now, heartbeat, held, rearm=rearm)
            if name == "live":
                last = now
            events.put((name, output, watchdog.latched, now))
        else:
            was_latched = watchdog.latched
            output = watchdog.tick(now, None, held)
            if not was_latched and watchdog.latched:
                events.put(("expired", output, watchdog.latched, now - last, stalled.is_set()))


def run_case(mode):
    ctx = mp.get_context("spawn")
    instructions, messages, events = ctx.Queue(), ctx.Queue(), ctx.Queue()
    stalled = ctx.Event()
    supervisor = ctx.Process(target=safety, args=(messages, events, stalled))
    child = ctx.Process(target=policy, args=(instructions, messages, stalled))
    processes = [supervisor, child]
    semantic = []

    def expect(name, output, latched):
        event, actual, actual_latched, elapsed, *extra = events.get(timeout=5)
        if name == "expired" and mode == "stall":
            assert extra == [True]
        assert (event, actual, actual_latched) == (name, output, latched), (
            event,
            actual,
            actual_latched,
        )
        semantic.append({"event": event, "output": list(actual), "latched": actual_latched})
        return elapsed

    try:
        supervisor.start()
        child.start()
        expect("boot", (0.0, 0.0), True)
        instructions.put(("rearm", 0, True))
        expect("rearm", (0.0, 0.0), False)
        # Ensure a later integer millisecond than rearm, independent of policy scheduling.
        time.sleep(0.04)
        instructions.put(("live", 1, False))
        expect("live", COMMAND, False)
        instructions.put(mode)
        if mode == "stall":
            assert stalled.wait(5)
        if mode == "exit":
            child.join(5)
            assert not child.is_alive() and child.exitcode == 0
        elapsed = expect("expired", (0.0, 0.0), True)
        assert 100 <= elapsed <= 5000
        assert child.is_alive() if mode == "stall" else child.exitcode == 0
        if mode == "exit":
            child = ctx.Process(target=policy, args=(instructions, messages, stalled))
            processes.append(child)
            child.start()
        else:
            instructions.put("release")
            child.join(5)
            assert not child.is_alive() and child.exitcode == 0
            child = ctx.Process(target=policy, args=(instructions, messages, stalled))
            processes.append(child)
            child.start()
        instructions.put(("no_rearm", 2, False))
        expect("no_rearm", (0.0, 0.0), True)
        instructions.put(("healthy_rearm", 3, True))
        expect("healthy_rearm", (0.0, 0.0), False)
        time.sleep(0.04)
        instructions.put(("resumed", 4, False))
        expect("resumed", COMMAND, False)
        instructions.put("exit")
        child.join(5)
        assert not child.is_alive() and child.exitcode == 0
        messages.put("stop")
        supervisor.join(5)
        assert not supervisor.is_alive() and supervisor.exitcode == 0
        return semantic, elapsed
    finally:
        for process in processes:
            if process.pid is not None:
                if process.is_alive():
                    process.terminate()
                process.join(5)
                process.close()
        for channel in (instructions, messages, events):
            channel.close()
            channel.join_thread()


def main(path):
    cases = {}
    timing = {}
    for mode in ("stall", "exit"):
        cases[mode], timing[mode] = run_case(mode)
    Path(path).write_text(
        json.dumps(cases, sort_keys=True, separators=(",", ":")) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(json.dumps(timing, sort_keys=True))


if __name__ == "__main__":
    main(sys.argv[1])
