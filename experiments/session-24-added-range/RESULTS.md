# Session 24: one added range sample for action disambiguation (TRA-46)

The frozen ADR0030 experiment used 20 synthetic controlled pairs (layout IDs
28600--28619). In every pair the compact9 inputs matched exactly; the added
5.625-degree ray separated the worlds. Both candidate pure-turn actions were
accepted without contact, and the one-step central-range oracle selected
different actions in each pair.

The fixed added-sample policy selected the oracle action in 40/40 worlds and
had 0.000 m mean regret. The compact9-only constant baseline was correct in
20/40 worlds and had 0.56075 m mean regret. All pre-registered structural and
score gates passed. These are deliberately constructed counterexamples; the
experiment does not estimate their frequency in natural scenes or validate a
physical sensor, calibration, safety system, or general policy value.

## Reproduction and checks

Run `uv run --offline --frozen python -m d4x.observation_disambiguation
--output experiments/runs/added-range-<new-name>` and choose a fresh output
directory. Two replays (`added-range-c` and `added-range-d`) were byte-identical.
`tests/test_observation_disambiguation.py` also repeats the experiment with
Python socket, connection, and DNS hooks denied and independently checks the
ray geometry, action scores, counts, and artifact hashes. Result: 1 passed.
Ruff check, Ruff format check, and strict mypy on the changed source and test
passed.

## Frozen evidence hashes

Protocol SHA-256: `d211b94aab581cdf10c07bc34853343fea7e9754f9a68862e423d6ef2189c4ee`
Lock SHA-256: `3faf7ad1a69fec4908e33c5c28672dbd0461cb2a45540b833181738e8e640d38`
Experiment source SHA-256: `da5c256d9ac09083ddb98668c08121e4ce897685b6db9bc4bf503064565ba124`
Test source SHA-256: `47ab3f915971817454d279965c7c6371d9a5361a0c101fa5a414d7aa06b3bb04`

Output hashes (identical for both replays):

- `pairs.json`: `f7fd9656dc917381dfc4249259b255af75fd95d7ef391a29f54a6657cef32067`
- `report.json`: `94eaa0ab6b5243b06749484286947b922ede2c6310316722ac52183fdb2efbf7`
- `manifest.json`: `584b6b717113f58730b4970d6638bca8c9ac271ae2207cbf21eaf89864a4be7d`
