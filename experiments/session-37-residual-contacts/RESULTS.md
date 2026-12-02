# TRA-46: residual guarded contact diagnostic

ADR 0061 was committed as `a3e4a3049bb67e181131e28be7ee8de45beee8b7` before the audit. This is post-hoc analysis of the already-spent TRA-63 evaluation, not a fresh evaluation or a policy test.

All 13 guarded contact episodes across eight distinct scenes replayed with every archived result field identical, including 138 total contact ticks and zero interventions. Their original archive contains total contacts, not first-contact timestamps; first contact is reconstructed from the deterministic replay, not independently verified against a timestamp in that archive. The five archived models and the episode artifact were verified against the committed session-36 `verification.json`; model contents were validated through `InverseMemory.record`, frozen, and round-tripped exactly. The unchanged supervisor, guard, learner observations and simulator supply the replay.

At the immediate pre-contact tick, all 13 actual commands had negative center velocity. Neither three nor nine forward rays measured <=0.18 m in any case; nine alone therefore supplied a usable forward cue in 0/13, below the preregistered three-case screen. No contact trajectory had a nine-ray threshold crossing at any earlier tick either. At the matched comparison tick, the 13 noncontact controls likewise had 0/13 three-ray and 0/13 nine-ray crossings; no control ended before its matched tick. This is a deliberately matched small control set, not a population-wide false-positive rate. Commands and matching distances are in `cases.json`; repeated commands and scenes limit independence.

For geometry audit only, each first-contact pre-state has nearest wall clearance 0.001–0.023 m, while the nearest circle clearance is at least 0.906 m. The 50 ms maximum center travel is 0.03 m. These clearances and the simulator's swept disk collision check support wall contacts during reverse movement, not an attribution to a missing intermediate front ray. Turning is present in the wheel commands; this study does not separate its causal role. True state and obstacle locations were recorded only after the learner produced its commands and never enter its features. A rear-facing sensing or reverse-control idea would require separate design, preregistration and independent evaluation; no change is tested here.

## Reproduction and verification

From the repository root, using the existing Windows Python 3.12 environment with NumPy 2.5.5:

```powershell
../d4x/.venv/Scripts/python.exe -m d4x.contact_diagnostic ../d4x-tra55-practice/experiments/runs/session36-preventive-1 runs/tra46-residual-2
../d4x/.venv/Scripts/python.exe -m d4x.contact_diagnostic ../d4x-tra55-practice/experiments/runs/session36-preventive-1 runs/tra46-residual-3
```

Both create-only runs deny Python socket creation, connect, connect_ex and DNS; each produced `traces.json` SHA-256 `fd9641d8dd631f1c28f1072180b35665d9f46757fb830d58ee56ae47a632fbc9`. This is a Python-level network restriction, not an OS-level network audit. `cases.json` is a compact extraction of the matching full trace, SHA-256 `2b0d4a0f7d3219e11b08a61b03691ebc2341aefce71cf9f434ee030c12250b9d`; the full ignored traces contain all pre-step observations, applied commands, collision flags and audit geometry. Original archived data remain unchanged.

Focused pytest: 3 passed; Ruff check and formatting passed on the two changed Python files; configured mypy passed on 113 source files. An initial attempt to use uv encountered cache access denial, and the sibling practice environment lacked NumPy; the existing main-project environment ran all final checks. This ideal-ray simulation does not establish physical sensing, braking or safety.
