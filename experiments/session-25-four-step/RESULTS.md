# TRA-56: four-step reachability audit

ADR 0032 was frozen and pushed as `86c1f1d` before implementation and evaluation. Reproduce offline from the repository root: `.venv/Scripts/python -m d4x.four_step_audit --output NEW_DIRECTORY`. The output directory must not exist. `scenes.json.gz` retains all candidate plans and step evidence; action indices and field names are embedded. `manifest.json` hashes executed source files, protocol, lock and the other artifacts.

On 20 natural scenes 28900–28919, the unique three-step prefixes achieved a safe ceiling of **30/60**, versus **38/60** at four steps. The gain was 8/60 but four steps won only 7/20 scenes, below the pre-registered 12/20 gate; therefore the gate failed. Mean best safe errors were 0.2445733751 m and 0.1515045120 m. Both sets had zero candidate incidents. No per-scene ceiling decreased. This is an oracle ceiling, not a causal policy or proof of physical safety. The conditional causal experiment was not performed; 28920–28939 remain unused here.

The range-censor diagnostic found all endpoint observations at the 2 m cap in 2/20 scenes at three steps and 0/20 at four steps. It does not explain every missed goal. Per run, the actual audit executed **192,080 simulator steps** across 48,020 four-command candidates; 6,860 distinct three-command prefixes were derived from those same executions, not separately executed. Two preliminary full runs and the two final full runs used these same frozen scenes; each full run cost 192,080 steps. Focused one-scene replay tests add execution beyond those full runs.

Two final offline runs matched byte-for-byte, with SHA-256:

- `scenes.json.gz`: `df8345ffe9981d9cb2a0536c70e20fee8131278540fa861061731c93cd911782`
- `report.json`: `4def79bca522b73d438a4a3f5370677c94afe68a70d225c7476815aed7567a40`
- `manifest.json`: `3075ecc98c99af5693a9902c4176316b024904bdb9141e84d7495a7536bfdff2`

Focused horizon, previous reachability and movement tests: 9 passed. Ruff and strict mypy passed on changed Python files. Tests cover enumeration, no-op extension, prefix-only incident gating, endpoint scoring, aggregation, deterministic replay and output non-overwrite. Reserves 100–104 and 28400–28439 were not used. No hardware evaluation.
