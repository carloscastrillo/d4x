# TRA-56: bounded turn and advance

ADR 0022 was frozen as e1a5911 before implementation or evaluation. Run from
the repository root with `python -m d4x.movement_planning --output NEW_DIRECTORY`.
The preserved manifest identifies the protocol, source, lock and artifacts.
All three output files matched a second independent run byte for byte.
The full candidate audit is retained locally at
`experiments/runs/movement-first-scenes.json` and
`experiments/runs/movement-replay/scenes.json`; its SHA-256 is
`a1811fcd1ba5548c9cc00ec12eef8f6aafe1ad6f8cb1c2f498d299bc4a4cde5a`.

On 20 paired scenes and 60 goal queries, turn-only achieved 19 successes
and the larger turn-and-advance set achieved 29. Their safe exhaustive ceilings
were respectively 19 and 29. Mean final absolute error was 0.323322m and
0.309929m; mean regret versus the safe oracle was 0.006118m and 0.010522m.
The advance planner won 10 of 20 scenes and had no selected-plan incidents.
Despite the 10/60 success gain, the frozen gate fails because it required at
least 12 scene wins. The actual improvement is restricted to this bounded task.

Auditing 64 plans per scene used 3,840 steps; turn-only is the 27-plan subset.
No selected plan had an incident. These are ideal simulated rays and nominal
motion, not evidence of physical safety, learned planning or navigation. The
goal ceiling is an audit oracle with simulator outcomes, unavailable to the
planner. Seeds 26000–26019 are spent; reserve 100–104 remains untouched.
