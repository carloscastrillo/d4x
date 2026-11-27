# TRA-56: multi-length advance

ADR 0024 was committed and pushed as 813e729 before implementation or evaluation.
Run from the repository root with `python -m d4x.multi_length_planning --output NEW_DIRECTORY`.
Both independent runs matched byte for byte. Their full candidate audits remain
locally at `experiments/runs/multi-length-first/scenes.json` and
`experiments/runs/multi-length-replay/scenes.json`, both SHA-256
`b11d66e92506921f8b0480d8051cabed14b223e7d570dcffd51ee764d6f91ecb`.
The compact report and manifest are retained here; report labels `turn` and
`advance` mean baseline 0.45 and augmented 0.45 plus 0.90, respectively.

Across 20 paired scenes and 60 goals, selected successes were 25 and 29;
independently audited safe ceilings were 25 and 29. Mean selected error was
0.264588m and 0.254354m, mean safe oracle error 0.262288m and 0.250675m,
and mean safe regret 0.002300m and 0.003680m. The augmented set won 4/20
scenes and neither selected set had incidents. The frozen gate fails: its
required gain was six successes and 12 scene wins. The oracle audits all 125
plans per scene (7,500 total steps), and is unavailable to the planner.

Seeds 28000–28019 are spent; original reserve 100–104 remains untouched.
This bounded simulation result does not establish physical safety, learning,
navigation or general readiness.

The manifest records the exact source bytes used in both runs. Windows wrote
`movement_planning.py` and `multi_length_planning.py` with CRLF; Git stores LF.
The executed files are preserved in `experiments/runs/multi-length-executed-source/`.
Both compare byte-for-byte with their staged counterparts after replacing CRLF
with LF; there are no other differences. Their executed -> Git SHA-256 hashes:

- `movement_planning.py`: `00c40375999617b176fd3f7d9ce667174ecbeab0ddc6fc23258db5ed2e56769d` -> `bd1bec3f6cca6f4e31a369e7d505da6019ca291ed7261c3903ee3326ffc5a801`.
- `multi_length_planning.py`: `2d4a87f0ed919851fa59376b9ab9049e37fd88644c5af3e0baf7ea7ada3ad329` -> `02f5ec21701a489edd8a722995558d352e85fa9870bc435945f0023c19ebe9bd`.

The unchanged ADR 0022 default runner was replayed separately on its historical
scenes: its `report.json` matched the archived report byte for byte.
