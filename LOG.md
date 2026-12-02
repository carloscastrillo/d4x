# D4X engineering log

This document records **verified progress**, not a speculative transcript. Entries must include a date, Linear issue IDs, changed components, tests run with outcomes, unresolved risks, and next action.

## 2026-11-22 — Initial handoff documentation
- Scope: repository bootstrap documentation and preservation of the preexisting MSE-X specification and issue export.
- Linear: Existing project P-TRA-2 renamed to D4X; 10 parent issues and 68 child issues remain.
- Tests: No source-code test suite has been implemented or run at bootstrap.
- GitHub: confirmed `carloscastrillo/d4x` exists with **private** visibility on `main`. Committed project README, AGENTS.md, LOG.md, ROADMAP.md, CODEX_HANDOFF_PROMPT.md, D4X PRD, original MSE-X PRD, 68-issue historical CSV, .gitignore, .env.example, and reference/ADR notes.
- Validation: checked repository accessibility and CSV schema (9 columns; 68 historical issues). No source-code test suite has been implemented or run.
- Pending: Codex to audit live Linear dependencies, establish Python development environment, implement the first measured simulation baseline and open a traceable PR.

## 2026-11-22 — Session 01: measured ground simulation baseline
- Entry issue: TRA-31, the only unblocked child at inspection. Supporting branch
  artifacts: TRA-32, TRA-38 → TRA-39 → TRA-41 → TRA-42. Existing tracker blockers
  remain; acceptance/review is pending, and no epic or physical gate is closed.
- Audit: read all mandatory documents and all 78 live issues including priorities
  and relations. Verified 80 blocking edges form a DAG; historical CSV matches
  all 68 child dependency sets. Six conventional priority mappings differ from
  Linear; retained live values. Snapshot: `docs/linear-snapshot-2026-11-22.json`.
- Architecture: `docs/adr/0001-minimal-ground-simulation.md` records critique,
  primary research/API references, alternatives and deferred cognition/hardware.
  `docs/session-01-plan.md` fixes scope, protocol, falsification checks and
  preliminary risks. TRA-33's full physical FMEA remains open.
- Implementation: Python 3.12.10 / uv lock, standard-library runtime, finite-disk
  differential simulator, seeded obstacles, three ideal range rays, synthetic
  energy, action saturation/rejection and stop guards. Two scripted controls,
  paired evaluation, per-step JSONL, CSV, SHA-256 manifests and SVG episode views.
  Custom API does not claim Gymnasium conformance; TRA-43 remains open.
- Checks actually run: pytest 18 passed; ruff check/format passed; strict mypy
  passed (7 source files). Fresh cache-only `uv sync --offline --locked` and all
  checks passed in `.offline-venv`. Full experiment executed twice in tests with
  Python sockets/DNS denied; all artifact bytes matched.
- Review cleanup: removed repeated substep calculations and JSONL rereads;
  simplified the network-denial fixture. Fixed partial-edge grid normalization
  with a regression verified failing before the fix and passing afterward.
  Canonical source/artifact line endings preserve SHA-256 evidence through Git.
- Experiment: 10 episodes, seeds 0–4, 4,000 transitions, 400 steps each. Mean
  coverage: random 4.03%, heuristic 20.97%; mean energy: 43.48 vs 51.65 synthetic J;
  attempted contact steps: 57.2 vs 0. No learning claim, tuning or holdout run.
  Compact evidence and interpretation: `experiments/session-01/RESULTS.md`.
- Risks: synthetic energy/dynamics, ideal sensing and only five scenes. Simulator
  stop/collision guards do not validate physical E-stop, watchdog or radio
  isolation. No purchases, robot actuation, flight or learning implemented.
- GitHub: private repository and authenticated account `carloscastrillo` verified;
  branch `tra-31-simulation-baseline`, based on `dca19ab`. PR publication and live
  CI result are recorded in the follow-up entry after publication.
- Next: accept/review the baseline chain, complete TRA-33, then TRA-43 adapter and
  TRA-52 dataset split/provenance before any learned-goal claims.

## 2026-11-22 — Session 01 publication and remote validation
- GitHub: [PR #1](https://github.com/carloscastrillo/d4x/pull/1) open against main;
  implementation commit `bd0c5f17d7f8fc729c86f25044d92dbcadaa6ec4` on
  `tra-31-simulation-baseline`. Repository remains private; no merge performed.
- Remote validation: [Simulation checks, run 2](https://github.com/carloscastrillo/d4x/actions/runs/45042139491)
  completed successfully on Ubuntu for the implementation commit. The workflow
  provisions dependencies, then runs offline ruff, formatting, mypy and pytest.
- Linear: TRA-31, TRA-32, TRA-38, TRA-39, TRA-41, TRA-42 are In Progress with PR #1
  attached. TRA-31 has the evidence/limits comment; review and acceptance remain
  pending. Existing dependency edges are preserved; no tasks/projects recreated.
- Results: source/config/compact-artifact hashes checked against both working
  files and staged Git bytes before publication. Raw trajectories and SVG views
  are local under `experiments/runs/session-01-release/` and reproducible.
- Next action: review/accept the baseline and reconcile issue completion on
  merge; continue with the existing scientific/safety tasks described above.

## 2026-11-22 — Baseline review correction before session 02
- TRA-31 / TRA-41: independent review found a P2 scientific-control defect:
  scene and policy RNG objects used the same seed and replayed identical draws.
  Reproduced the first random left command equalling initial heading / pi.
- Corrected policy seed domain to `d4x-policy-v1:<seed>`; scene/config unchanged.
  Regression verified failing before the fix, passing after it. All 18 tests,
  ruff and mypy pass. No other material review findings.
- Preserved the three original numerical artifacts under `session-01`; added
  an explicit limitation annotation and a new `session-01-reviewed` run.
  Corrected random mean coverage 4.7222%, contact attempts 14.4, energy 43.3088 J;
  heuristic unchanged at 20.9722%, 0 and 51.6500 J (synthetic).
- No learning, held-out claim or hardware work. Next slice adds the Gymnasium
  contract and split/provenance dataset, dependent on this reviewed baseline.

## 2026-11-22 — Session 02: Gymnasium and scene-disjoint dataset
- TRA-43 / TRA-52: prepared on `tra-43-gym-dataset`, stacked on reviewed baseline
  `db2ab78` / PR #1. Existing Linear blockers retained, both issues In Progress;
  this branch does not declare upstream acceptance or close any physical gate.
- Added a thin Gymnasium adapter: normalized five-value sensor observations,
  two wheel actions, deterministic seeding, terminal/truncated flags and neutral
  reward. Official checker passes; no Gym rendering/registration or RL learner.
- Added dataset build/verify commands reusing the baseline runner. Frozen split:
  5 train, 5 validation and 5 test scenes; 30 episodes / 12,000 transitions,
  4,000 per partition. Same-scene controls remain together. No pose/map truth
  in learner records, no use of test data for fitting or model selection.
- Verified scene identities, counts, consecutive transitions, terminal records,
  JSON strictness and all file checksums. Tests reject corruption, overlap,
  misplaced scene identity, hidden observation fields and broken lifecycle.
- Checks: 35 pytest cases passed (10.60 s offline environment), official Gymnasium
  checker passed, ruff lint/format passed, strict mypy passed (11 files).
  Full dataset built twice with Python sockets denied and byte-identical output.
  Cache-only uv sync succeeded with Gymnasium 1.4.0 / NumPy 2.5.5.
- Actual persisted dataset: `experiments/runs/session-02-dataset/`, 77 files,
  17,690,802 bytes; plain-Python build and standalone verify both passed.
  Compact evidence: `experiments/session-02/RESULTS.md` and manifest copy.
- Decisions and limits: `docs/adr/0002-gymnasium-and-scene-splits.md`; hashes are
  integrity checks, not signatures. Scene disjointness is not OOD evidence.
  Neither the new adapter nor the data demonstrate learning or physical safety.
- Next: review/accept PR #1 and this dependent slice, then TRA-53 dynamics-model
  baseline with train-only fitting, validation-only selection and frozen test.

## 2026-11-22 — Session 02 publication
- [PR #2](https://github.com/carloscastrillo/d4x/pull/2) opened with base
  `tra-31-simulation-baseline` and head `tra-43-gym-dataset`, implementation
  commit `d799d01ad1ed377ddd03a84944e0cff71bb29095`. Both PRs remain open;
  review/integration order is #1 then #2. No automatic merge or issue completion.
- [Branch CI](https://github.com/carloscastrillo/d4x/actions/runs/45045547670)
  passed for the implementation commit. The separately triggered PR check was
  queued at this log entry; local full checks already passed as recorded above.
- TRA-43 / TRA-52 link to PR #2 and remain In Progress, with the original
  blockers intact. TRA-52 has detailed evidence and limits; TRA-41 records the
  baseline RNG correction and preserved historical numbers.
- Source hashes and the compact manifest were checked against staged Git bytes.
  Working copy was clean after the implementation commit and branch publication.

## 2026-11-22 — Final code review and authorized integration
- Owner explicitly requested review and merge of PR #1 and PR #2, in order.
  Authenticated GitHub account and private repository verified again; no pending
  review threads or change requests on either PR.
- PR #1 reviewed at `db2ab780353365df83cb31125c787b405f0b7690`: no material fixes
  required. Exact-commit verification: 18 tests passed; an additional 10,000
  steps across 50 scenes maintained finite state, bounded/decreasing energy,
  arena containment and no obstacle penetration. Reviewed evidence hashes match.
- PR #1 merged into main as `6f0557de98d2428f468c2df05e140b43dc3b5788`.
  TRA-31/32/38/39/41/42 marked Done for the accepted software slice; no epics or
  physical safety gates closed. Historic initial results remain annotated.
- PR #2 reviewed at `27aed7fe47385e293c18dd237c436ce6f7ab7d2e`: no material fixes
  required in Gymnasium lifecycle, data separation/provenance or integrity model.
  Combined suite rerun: 35 tests passed (9.81 s), ruff lint/format and strict
  mypy passed; persisted 12,000-transition dataset verified again.
- PR #2 retargeted to main after PR #1 merge. This integration commit incorporates
  the main ancestry and records review acceptance; simulator/dataset source and
  frozen numerical artifacts are unchanged. Final merge follows CI at this head,
  with the merge commit and issue closure recorded in GitHub/Linear.
- Limits: software review does not demonstrate learned autonomy, physical
  dynamics or hardware safety. TRA-33 FMEA remains open. After integration,
  TRA-53 is the next scientific model experiment enabled by the dataset.

## 2026-11-22 — Session 03: first fitted sensor-dynamics predictor
- TRA-53 unblocked by completed TRA-52; branch `tra-53-dynamics-baseline`, based
  on merged main `701f67c`. PR #2 is merged as that commit; eight foundation/data
  tasks are Done. TRA-53 stays In Progress; no latent/uncertainty completion claim.
- Protocol committed before first frozen-data fit as `a360d17`: train-only
  normalization/fits, validation-only alpha selection, then one test evaluation.
  Quadratic ridge predicts only three next ranges; no pose/map/time/energy/IDs
  as inputs. Controls: persistence and separately selected no-action ridge.
- Mean test scene MSE: persistence 0.00517544, ridge 0.00375233, no-action
  0.00511554. Ridge improves 27.5%, on all five scenes; paired descriptive 95%
  interval of difference [-0.00185997, -0.00098623]. Alphas 0.001 / 0.1.
- 37 tests pass, lint/format and mypy pass. Separate full experiment replay is
  byte-identical. Synthetic action-dependent held-out dynamics and artifact/
  manifest binding verified. No additional dependencies or hardware actuation.
- Evidence: `experiments/session-03/RESULTS.md` plus models/metrics/provenance.
  Full-manifest pin intentionally requires preserved historical dataset sources
  and runtime; new provenance requires a separately frozen protocol.
- Limits: supervised one-step prediction only, five in-distribution test scenes,
  no calibrated uncertainty or learned latent encoder. Test scenes are now used;
  no future tuning against them as if untouched. Reserved 100–104 remain unused.

## 2026-11-24 — Session 04: latent models and scene-block uncertainty
- TRA-53 continuation in [PR #3](https://github.com/carloscastrillo/d4x/pull/3).
  Review reproduced a P2 reproducibility defect: identical regenerated learner
  records were rejected when collector/runtime provenance changed the manifest.
  Pin exact config/learner-file content instead; keep verified full-manifest
  hashes as lineage. Rebuilding the original dataset now reproduces every
  original numerical model result exactly. Historical artifacts are unchanged.
- Protocol, data recipe and ADR 0004 committed as `bc4c224` before fresh data
  collection or latent/calibration outcomes. Fit learned 2D/3D PCA encoders on
  original training ranges, action-conditioned latent delta regressors on train
  transitions, and choose alpha only on original validation. Frozen original
  ridge/no-action models restored from the SHA-pinned session-03 artifact.
- Collected 20 fresh calibration and 20 fresh evaluation scenes, plus the five
  original training scenes: 90 episodes / 36,000 transitions. Full local data:
  `experiments/runs/session-04-data/`, 197 files / 53,045,649 bytes. Scene/seed
  exclusions and exact training/environment identity verified. Scene maxima,
  not correlated timesteps, define conformal scores; radii frozen before test.
- Fresh mean scene MSE: persistence 0.01505469, ridge 0.01360190, no-action
  0.01436096, PCA2 0.02537997, PCA3 0.01364199. Ridge improves 9.65%; compressed
  PCA2 worsens error 68.59%. The original five-scene 27.5% result is not a
  general improvement guarantee. PCA3 is a learned rotation, not compression.
- Ridge intervals cover 18/20 complete scenes, but average 94.54% of sensor
  support (1.891 m of 2 m). Every predictor fails the predeclared usefulness
  gate (observed scene coverage >=90% AND mean width <=50%). Keep this as a
  research baseline; the result does not justify planning or physical safety.
- Validation: 53 tests passed (47.17 s), ruff lint/format and strict mypy
  passed (15 files). Synthetic latent prediction, discarded-component/target
  invariance, finite-sample order statistic, clipping, complete-scene coverage,
  frozen-model identity and overlap rejection are checked. Separate full replay
  matches all four final-source artifact bytes. Independent code review found
  no material remaining defects; simplify findings were applied and rechecked.
- Compact evidence: `experiments/session-04/RESULTS.md`, point models,
  calibration scores/radii, evaluation report, source/artifact hashes and a
  fresh-data manifest copy. Current-code reconstruction is documented. CI for
  the updated head is checked at publication and recorded in GitHub/Linear.
- TRA-53 remains In Progress; no downstream issue or physical gate is closed.
  Scene exchangeability is assumed, not established; no OOD, multi-step,
  epistemic/aleatoric or autonomous-goal claim. Evaluation seeds 5000–5019 are
  now spent; reserved 100–104 remain unused. Next scientific decision: a newly
  frozen partial-observability/history experiment before adding model complexity.

## 2026-11-24 — Session 05: one preceding observation/action
- TRA-53 / PR #3 continuation. ADR 0005, history parameters and new scene recipe
  frozen as `ee4615f` before collection or outcomes. TRA-54 remains dependent;
  a one-step finite history diagnostic does not implement recurrent memory.
- Added preceding ranges/executed action, aligned within each episode; omitted
  the first transition from every control. Matched train/selection each 3,990
  rows; fresh calibration/evaluation each 15,960. Exclude original and SHA-pinned
  session-04 scene IDs/seeds. Fresh raw data: `experiments/runs/session-05-data/`,
  197 files / 53,044,154 bytes, 36,000 transitions including reused training.
- Reused ridge, validation-only alpha selection and scene-block calibration.
  New controls: matched current-only and duplicated-current inputs. Alphas
  selected as 0.001 / 0.001 / 0.1 for current/history/duplicate respectively.
- Negative primary result: history MSE 0.01892938 versus current 0.01716942,
  10.25% worse mean error despite improvement in 14/20 scenes. Paired mean
  difference +0.00175996. Duplicate control MSE 0.01728204. History improves
  random-policy prediction but worsens heuristic-policy prediction; no causal
  claim or post-test tuning. The predeclared history criterion fails.
- All six predictors fail the coverage/width usefulness gate again. History
  covers 17/20 complete scenes with 94.49% mean support width. Do not promote
  this variant to planning or infer that greater memory complexity is justified.
- Final checks: 56 tests passed (60.27 s), ruff lint/format and strict mypy pass.
  Exact interleaved-episode history/targets, hidden-history held-out prediction,
  missing-history rejection, model restore, matched counts, prior-scene
  exclusion and exclusion SHA are checked. Independent review found no material
  defects. Simplify selection duplication fixed and full checks rerun.
- Two full final-source runs match all four artifact bytes. Numeric outcomes
  survive cleanup; session-04 report reproduces exactly under current code.
  Python sockets/DNS denied for tests and full experiments. Evidence and full
  recipe: `experiments/session-05/RESULTS.md` plus compact JSON artifacts.
- No issue or physical gate closed. Evaluation 7000–7019 is now spent;
  reserved 100–104 untouched. Next candidate investigation: training-scene
  learning curve and tail-error diagnostics under a newly frozen protocol.
  Updated-head CI is verified at publication and linked in GitHub/Linear.

## 2026-11-24 — Parallel research follow-ups
- Owner authorized the five proposed steps in parallel. New branch
  `tra-33-55-56-58-research-gates`, stacked on PR #3; draft PR #4. No automatic
  merge of either major PR. TRA-53 accepted for its documented research scope
  after exact-commit source/artifact hashes and CI/review evidence were checked.
  Its original criteria do not require positive outcomes or planning confidence.
  Acceptance: `docs/acceptance/TRA-53.md`; marked Done in Linear. No physical
  gate or entire epic is closed. TRA-33/55/56/58 started with blockers retained.
- Protocols/recipes for uncertainty, conditional rollout and goal candidates
  frozen as `1213608` before new data or outcomes. Independent file scopes used
  for parallel work. Reserve seeds 100–104 remain unused.
- TRA-56 executed on 20 fresh scenes 11000–11019: identical 15,840 starting
  windows per horizon/predictor. Ridge scene MSE at 1/3/5 steps is
  0.00780664 / 0.01855538 / 0.03097575; persistence at 5 is 0.04861797.
  Horizon-5 absolute-error p95 is 0.395 normalized (0.790 m), above 0.2 m gate;
  prior interval gate also fails. Conditional on recorded executed actions,
  not planner-generated actions. Two full runs match report/manifest bytes,
  sockets/DNS denied; arithmetic recursion/clipping test passes. No planner
  promotion; TRA-56 stays In Progress.
- TRA-33 preliminary FMEA and reproducible simulation/future-bench protocol:
  `docs/safety/`. Clearly records absent independent watchdog/physical e-stop,
  electrical/rotor/battery hazards and unvalidated real sensor coverage.
- TRA-55 and TRA-58 modules/protocols/tests prepared in parallel. Their final
  benchmark/replay and acceptance must be recorded from actual execution,
  not inferred from code existence. Integrated first run: 73 passed, 1 failed
  (goal fixture supplied 2 seeds to a contract requiring at least 5); correction
  and final checks pending at this entry. Draft status preserves that boundary.
- Account five-hour budget reached 15%, then 5% remaining; owner requested stop
  if either usage limit exhausts. No reset/purchase requested or consumed.

## 2026-11-25 — Resumed and validated parallel research
- Resumed after the observed five-hour quota reached 100%. Last saved draft
  implementation `c33ad9a` had not been pushed; PR #4 still contained only the
  frozen protocols. The background uncertainty experiment had completed locally.
  No account reset/purchase was consumed. Work continues under the renewed window.
- Fixed only the synthetic goals fixture: it now supplies five distinct TRAIN
  and VALIDATION scene identities, preserving its 16 known observations per
  split. Production minimums/guards remain unchanged. Added variable-action
  recursive arithmetic and a real dataset-to-rollout test for episode boundaries,
  identical horizon windows and future target offsets.
- Final suite: 76 passed (27.48 s); ruff lint/format and strict mypy pass
  (21 files). Simulator-only suite: 13 passed (0.08 s). Independent correctness
  reviews of all three modules and safety found no material defects. Four
  simplify angles completed: reused helpers retained; redundant tail aggregate
  branch removed; repeated scene/policy string-array construction cached once;
  research logic remains separate from any safety/actuation authority.
- TRA-55: 5/20/50 nested training scenes on a common fresh 20-scene evaluation.
  Ridge mean scene MSE 0.01014743 / 0.01283149 / 0.01094852; 50 versus 5 worsens
  mean MSE 7.89%, improves only 3/20 scenes, and worsens both policy strata.
  Mean scene p99 improves. Predeclared scaling gate fails; no size/test retuning.
  Known added Gaussian label noise is separated arithmetically from clean
  residual, not identified as physical irreducible uncertainty. TRA-55 remains
  In Progress. Final data: 80 scenes / 160 episodes / 64,000 transitions,
  337 files / 94,278,829 bytes. Two complete collections match every byte and
  original learner content; final fits/noise replay byte-identically and every
  scientific outcome survives cleanup. Separate collector/predictor lineage.
- TRA-58: supported PCA2 goal candidates, 32 per strategy over five seeds.
  Farthest-point TRAIN p95 nearest-goal distance 0.14695737 versus random
  0.21390976 (31.30% lower); all batches have 32 unique supported codes. Limited
  generation gate passes. Two goal runs match every artifact byte. Accept
  learned space/generator scope; no reaching, skill or competence claim and no
  closure of TRA-59/60. Original input lineage clarified in ADR 0008.
- TRA-33: accept preliminary current-system risk report/protocol, with explicit
  absent physical watchdog/cutoff/battery/rotor/sensor validation. TRA-34/36 and
  physical gates remain separate and unpassed. TRA-56 remains In Progress:
  conditional prediction is delivered, but readiness fails and action selection
  is absent. Acceptance boundaries: `docs/acceptance/parallel-research.md`.
- Compact results/methods/provenance: `experiments/session-06-uncertainty/`,
  `session-06-rollout/`, `session-06-goals/`. No old numerical artifacts changed.
  Evaluation seeds 10000–10019 and 11000–11019 are now spent; reserve 100–104
  untouched. Publication commit/CI and accepted task states linked in PR #4
  and Linear; PR #4 stays stacked on open PR #3, with no automatic merge.
- Ubuntu CI at `96efe37` then exposed an integration-test portability failure:
  75 passed / 1 failed because regenerated unused TRAIN/VALIDATION bytes differed
  from the Windows archive. Rollout does no fitting or feature loading from
  those partitions; original-model/prior SHA pins bind the predictor separately.
  Replaced their unnecessary byte comparison with original seed/geometry identity,
  retaining full checksum/lifecycle validation, TEST exclusions and environment.
  No platform skip, test-only production hook, model/data/gate retuning or change
  to consumed evaluation features. Regression reproduced failure before the fix
  and passes afterwards; independent review approves. Full rollout report is
  byte-identical and final manifests replay exactly. ADR 0007 records amendment.
  Final local suite after this correction: 76 passed (32.50 s); lint/format,
  strict mypy and all four cleanup angles checked again for the focused diff.

## 2026-11-25 — Integrated baseline and competence selector
- Owner instructed continued execution of the proposed next steps without
  stopping. Verified private repository, exact heads, successful CI and absence
  of outstanding review threads/change requests. PR #3 merged as
  `6c5d6e2c5d01c9ccc7415efe28db824fdcdb22ff`; PR #4 retargeted to main then
  merged as `462aa3e442652c00819a8015196282ee525abbd1`. Historical protocol
  commits preserved. New branch `tra-59-competence-progress` from updated main.
- TRA-59 unblocked by accepted TRA-58; marked In Progress. Protocol frozen
  as `3942889` before outcomes. Implements bounded score histories, balanced
  initialization, positive progress with empirical variance penalty and uniform
  exploration; no model error, pose/map or actuator authority in selector inputs.
- Synthetic controlled benchmark: progress/uniform/error final increasing-arm
  competence 0.90250 / 0.49975 / 0.56125; noise fractions
  0.07175 / 0.16425 / 0.15725. Limited gate passes, no post-outcome retuning.
  These are known mathematical learning curves, not evidence of robot skills.
- 86 tests passed (29.02 s), lint/format and strict mypy pass (23 files).
  Independent review approves; four simplify angles completed. Two full runs
  match all artifacts, sockets/DNS denied. Evidence: `session-07-competence/`;
  full 12,000-event log remains in ignored runs and is SHA-referenced.
- Research selector contract can be accepted separately from actual skill
  learning. Next dependent work is TRA-60 goal-conditioned practice in the
  simulator, with a protocol committed before real outcomes. No physical gate
  or autonomous-competence claim follows from this selector benchmark.

## 2026-11-25 — Goal-conditioned practice in the simulator
- TRA-59 accepted for its controlled selector contract, CI86passed at `6ef6b88`,
  [PR #5](https://github.com/carloscastrillo/d4x/pull/5). TRA-60 unblocked and
  started; protocol frozen as `9b9e13b` before actual simulator outcomes, with
  separate implementation/review roles. Branch `tra-60-goal-conditioned-practice`
  is based on PR #5 and does not imply its automatic merge.
- Learned inverse memory maps initial/desired sensor ranges to observed continuous
  constant wheel parameters; 800 attempts per learner/seed, progress and uniform,
  five training seeds and five training geometries. No pose/map/scene-ID feature.
  Frozen evaluation: 20 unseen scenes x eight pinned sensor goals x five seeds,
  twenty steps maximum, common success/stopping rule. Zero initially achieved
  exclusions in this frozen set; no updates during evaluation.
- Sensory success: trained progress 28.50%, untrained constant 10.75%, random
  10.25%, heuristic 5.00%; improvement in 5/5 seeds. Gate passes. Uniform learner
  reaches 28.875%, slightly higher: policy practice improves performance, but
  progress selection has no demonstrated advantage over uniform here.
- 98 integrated tests passed (73.19 s), lint/format and strict mypy pass
  (25 files). Twelve focused tests include two complete offline experiments.
  All fourteen artifacts/run match byte-for-byte; 8,000 training attempts,
  4,000 evaluation attempts and ten frozen model exports are SHA-referenced
  in ignored raw evidence. Root verified full replay, compact copies, source
  and input/protocol hashes. Independent correctness review approves; four
  cleanup angles found no justified changes. Evidence `session-08-reaching/`.
- This accepts bounded sensory goal-conditioned practice only. Motor primitive
  family, five training geometries, partial-observation aliasing and frozen
  previous goal candidates limit generality. No physical position reaching,
  world-model planning, emergent autotelia or hardware safety claim. Evaluation
  15000–15019 now spent; reserved 100–104 remain unused. Publication CI and
  Linear acceptance are recorded at the exact head; broad gates stay unpassed.

## 2026-11-25 — Unlabeled effect discovery and transfer diagnostic
- Continued at owner's request. Verified TRA-59/60 Done, PR #5/#6 open with
  successful exact-head CI; no additional major PR merged. Account five-hour
  window renewed automatically; no reset credit or purchase consumed.
- TRA-61 unblocked by TRA-60; started branch `tra-61-unlabeled-effects`, stacked
  on PR #6. ADR 0011 and experiment protocol frozen/published as `04a4446` before
  new outcomes. Only TRAIN practice regenerated; no old evaluation input.
- Selected 16 unlabeled sensory-effect options by farthest/random/repeated from
  800 examples per seed/source (five seeds, progress and uniform practice).
  Actual commands and 1--20-step durations retained; all options fixed before
  executing new scenes 17000--17019. Independent 32-option reference per scene.
- Negative result: FPS mean scene p95 coverage distance 0.367993 / 0.415159
  (progress/uniform sources), versus random 0.325105 / 0.337086: 13.19% / 23.16%
  worse, only 1/5 seed wins each. Transfer fraction 8.5625% / 7.5%, below 50%.
  Every repeated control collapses; exact same-scene training replay passes.
  Novel training effects alone do not establish context-independent skills.
- 109 tests passed (144.40 s); ruff lint/format and strict mypy pass (27 files).
  Eleven focused tests passed (72.16 s) before bounded-memory hash/comparison
  cleanup. Final full suite executes the frozen protocol twice with sockets/DNS
  denied: all six artifacts/run match exactly, 90,169,400 bytes each, including
  8,000 training attempts, 640 reference and 9,600 evaluation executions.
  Cleanup preserves numerical reports; current source/input/artifact hashes
  verified. Independent correctness review approves; all four cleanup angles
  complete. No dependency or scientific threshold changed after outcomes.
- Compact evidence: `experiments/session-09-discovery/`. Raw traces ignored;
  hash/comparison now stream large files. Actual durations and contact counts
  differ between strategies; no equal-consumed-budget or efficiency claim.
- TRA-61 remains In Progress and TRA-62 remains blocked. No physical, planning,
  general skill-discovery or emergent-autotelia gate passed. Evaluation
  17000--17019 now spent, reserve 100--104 untouched. Next unblocked work:
  TRA-63 calibration of stochastic exploration, without assuming transfer works.

## 2026-11-25 — Calibrated stochastic exploration abstains
- TRA-63 unblocked by accepted TRA-60. Branch `tra-63-calibrated-exploration`
  uses PR #7's bounded executor as a software dependency, without consuming
  discovery outcomes. ADR 0012/protocol committed/published as `fcab199` before
  outcomes. PR #7 CI passed on Ubuntu at `5207a48`, run `45646088939`.
- Regenerated only TRAIN; froze ten inverse memories before calibration.
  Four candidate Gaussian intensities, 40 calibration scenes 18000--18039,
  20 evaluation scenes 19000--19019, common queries/draws and true repeated
  control executions. Reused conformal order statistic with alpha/4 correction
  for per-model selection; rank40/40. No conditional/physical coverage claim.
- Negative result: all ten select inactive sigma0. Smallest-candidate radii
  0.328375--0.892612 exceed response tolerance0.1. Fixed sigma0.2 held-out
  response coverage is19%/15% for progress/uniform sources, mean response
  0.406140/0.415893; motor clipping21%/28%. Zero fallback has100% coverage but
  no exploration and continues the underlying learned action; it is not a stop.
- 118 tests passed (187.95 s); ruff lint/format and strict mypy29 files pass.
  Nine focused tests passed (44.43 s). Independent correctness review approves;
  all four cleanup angles complete. Final full protocol twice with socket/
  connection/DNS denied:16 byte-identical artifacts/run,54,365,234 bytes each,
  including8,000 training attempts,2,000 calibration and600 evaluation controls,
  ten model exports. Source/input/artifact hashes checked against final files.
  Explicit clipping diagnostics added without changing earlier outcomes.
- Evidence: `experiments/session-10-exploration/`; raw traces ignored. TRA-63
  remains In Progress (active seeds0/5 each, gate requires4/5). TRA-61 remains
  In Progress, TRA-62 blocked. No planner, hardware, intrinsic-information-gain
  or learning-benefit claim. Calibration18000--18039 is calibration-only;
  evaluation19000--19019 spent, reserve100--104 untouched.
- Refreshed all78 Linear issues:13 Done,8 In Progress (four epics/four children),
  57 Backlog. TRA-64 remains blocked by TRA-62; no bypass. Next useful unblocked
  foundation is TRA-44 observation contracts (blocker TRA-38 Done), which can
  support explicit sensor units/timing/validity before expanding observations.

## 2026-11-25 — Versioned observation contract
- TRA-44 unblocked by TRA-38; branch `tra-44-observation-contract`, stacked on
  PR #8. Perception epic TRA-23 started, not completed. New ADR0013 and
  `docs/observations.md` define version1 clock/units/masks/calibration/confidence.
- Frozen Channel/Frame and strict JSON decoder reject duplicate/unknown fields,
  nonfinite or Boolean readings, bad units, inconsistent masks, future captures
  and invalid header types. Missing components use None/false; unavailable
  modalities are absent. Metadata confidence stays unknown unless supplied.
- Real GroundEnv adapter maps three metric rays and synthetic energy without
  adding pose/map/scene features or changing existing Observation/Gym/datasets.
  CLI emits a404-byte valid example, SHA256
  `4b09171a28ac60b6e28b4b8d8014ff136b315fb6d904c315d12a3717cfa3a520`.
- 20 focused tests passed (0.22s); full suite138 passed (186.38s), Ruff check/
  format and strict mypy31 files pass. Tests execute two complete40-step
  simulator episodes with exact packet replay, real readings and explicit clocks;
  network denied across the entire suite. Independent correctness review
  approves; four cleanup angles found no justified changes.
- This delivers the contract, not physical sensing, temporal fusion, stream
  ordering/freshness, calibrated confidence probabilities or new policy inputs.
  No new scientific evaluation scenes consumed. Task acceptance/CI linked in
  PR/Linear; after acceptance, TRA-45 can test planar inertial sensing/bias and
  relative orientation against audit-only truth. Other perception tasks and
  hardware/planning/physical safety gates stay separate.
- PR #8 publication verified via REST after connector/GraphQL errors; exact-head
  Ubuntu CI passed at `d083a11`, run `45648825617`. TRA-63 remains In Progress
  despite successful software checks; no negative research gate bypassed.

## 2026-11-25 — Planar inertial sensing and calibrated relative yaw
- TRA-44 accepted at `b5a6e42`/PR #9 after exact-head Ubuntu CI138 passed,
  run `45650293698`. TRA-23 stays In Progress. TRA-45 unblocked, branch
  `tra-45-planar-imu`; protocol139b714 published before benchmark outcomes.
- Added gyro3/accelerometer3 surrogate with FLU axes, explicit discrete noise
  and constant bias; actual pose increments live inside the transducer/audit.
  Acceleration is an endpoint finite-difference proxy, not contact/flight physics.
  Five independent200-sample rest calibrations fit bias from measurements+g;
  all saved before moving trials. RelativeYaw takes only gyro rate/time/bias,
  starts0 without global heading and uses actual capture intervals.
- Frozen motion:20 fresh scenes20000--20019 x five noise seeds x random/heuristic
  x200steps =200 episodes/40,000 telemetry samples. Old controllers/features
  unchanged. Actual inertial/yaw packets use TRA-44; truth stays outside packets.
- Gate passes for each policy,5/5 seed improvements. Random raw/corrected
  endpoint RMS0.401664/0.016394rad (95.92% reduction); heuristic0.399306/
  0.018776rad (95.30%). Command odometry diagnostic is1.390384rad for random,
  ~1.06e-14 for heuristic: no universal claim that noisy sensing beats ideal
  wheel kinematics. Bias estimation errors are recorded, not used by estimator.
- 148 tests passed (210.42s); Ruff lint/format and strict mypy33 files pass.
  Ten focused tests passed (22.68s). Independent correctness review approves;
  four cleanup angles complete. Frame.to_dict removes one dump/parse per sample
  and returns independent containers; mutation isolation checked. Every prior
  nonmanifest raw artifact remains byte-identical after cleanup.
- Full frozen protocol twice under socket/connection/DNS denial: five identical
  artifacts/run,73,428,110 bytes each, including calibration samples/fits,
  episode metrics and40,000 raw sensor/audit rows. Final source/protocol/lock/
  artifact hashes checked. Compact evidence `experiments/session-12-imu/`;
  full raw traces ignored. Publication/CI/acceptance linked in GitHub/Linear.
- Accept only bounded planar inertial sensing and relative orientation. No
  absolute yaw, roll/pitch, flight stabilization, random-walk bias, real sensor
  calibration, physical safety or policy-learning improvement claimed. Prior
  failed planning/skill/exploration gates remain open. Evaluation20000--20019
  spent; reserve100--104 untouched. Next useful unblocked work is TRA-54
  contextual recurrent/episodic memory, with persistence/quota/corruption checks
  and an independent test of any predictive benefit.
- Prepublication staged comparison caught uv.lock CRLF on Windows versus LF in
  Git. Declared LF for the lock and normalized its working bytes; parsed TOML
  and dependency versions unchanged. Repeated all10 IMU tests (19.46s), including
  two full offline protocols under the final lock hash. Scientific source is
  identical to the148-test run and every nonmanifest artifact remains unchanged.
  Final verification/compact manifest refer to this last preserved replay.

## 2026-11-25 — Bounded recurrent and episodic memory
- TRA-45 accepted for planar sensing at `d6a1008`/PR #10 after exact-head CI148
  passed (45653288226); no physical/3D attitude gate closed. TRA-54 unblocked by
  accepted TRA-53, branch `tra-54-recurrent-episodic-memory` stacked on PR #10.
  Protocol8b7a7b2 published before fits or study outcomes.
- Added32-state fixed contractive reservoir (TRAIN normalizer, learned ridge
  readouts), FIFO256 contextual examples, deterministic nearest retrieval and
  create-only JSON checkpoints bounded to1MiB. Encoder identity/checksum/schema,
  state/cursor, finite domains, quotas and broken sequences checked on load/use.
  Frozen stores reject labels while allowing inference-state updates.
- Fresh70episodes/14,000 packets from TRA-45 transducer: TRAIN21000--21009,
  VALIDATION22000--22004, TEST23000--23019. Transitions3980/1990/7960, matched
  across current-linear/reset/recurrent/persistence/episodic controls. Inputs
  are current packet features plus actual executed next action; audit ignored.
  Five reservoir seeds share one dataset/device profile, not independent data.
  All models/checkpoints saved before TEST collection. Frame.from_dict reuses
  the same decoder without extra JSON round-trips; raw NDJSON remains strict.
- Predictive gate fails: recurrent mean scene MSE0.008261922 versus matched
  reset0.008243939 (0.218% worse),3/5 seed wins. Linear0.008546855,
  persistence0.008767721, episodic1NN0.094487200. No history benefit or tuning
  after TEST; poor FIFO predictor not promoted. Functional memory acceptance
  is separate from this predeclared predictive evidence gate.
- Full suite160 passed (264.22s), Ruff lint/format and strict mypy36 files pass.
  Thirteen memory tests now include an additional analytical ridge oracle;
  final unit group12 passed/1full-study deselected (2.06s). The unchanged study
  already ran twice in both focused12-test run (37.97s) and full suite.
  Checkpoint tests preserve nonzero-state continuation/recall and protect FIFO,
  freeze, corruption/recomputed invalid payloads, byte/record quota and overwrite.
- Full offline study:13 byte-identical artifacts/run,47,185,194 bytes each.
  Initial/final runs also match every artifact. Five recovered256-record
  checkpoints220,804--221,337 bytes;39,800 prediction rows. Source/protocol/IMU
  input/lock/artifact hashes checked; compact `experiments/session-13-memory/`.
  Independent code review approves; four cleanup angles complete. Gram/RHS
  cached once per design across four penalties before any outcomes; no new deps.
- Accept bounded recurrent state/contextual recall/persistence only after final
  publication checks. This is a fixed reservoir with learned readout, not a
  trained GRU or improved agent policy. Prediction/planner/skill/exploration/
  hardware gates remain unpassed. TEST23000--23019 spent, VALIDATION22000--22004
  selection-only, reserve100--104 untouched. TRA-88 can follow accepted storage
  foundations; TRA-50 is separately unblocked by the accepted IMU contract.
- Account five-hour remaining14% observed during validation; owner requested
  stop when either window exhausts. No reset credit or purchase consumed.
- Ubuntu CI at de6734b caught an unformatted Python fence in docs/memory.md,
  added after the last whole-tree format check. Reproduced locally, formatted
  the example, then whole-tree Ruff format/check pass (82 files). Executed the
  documented example successfully using a fresh ignored checkpoint path.
  Documentation-only correction; no scientific source/data/method changed.

## 2026-11-26 — Privacy and disconnected-operation policy
- Verified PR #11 at8906adc: CI45660425795 passed Ruff lint/format, strict
  mypy36 source files and161 tests (143.67s). The documentation correction did
  not change scientific code or outcomes. GitHub PR links the successful run.
  Linear connector returns Tool RetrieveEntities/UpdateIssue not found; browser
  fallback also failed. TRA-54 tracker closure remains pending, not reported
  as completed in Linear.
- TRA-35, previously verified unblocked by accepted TRA-31, branch
  `tra-35-offline-privacy-policy` stacked on PR #11. Added policy v1 separating
  authorized online development from fully local deployed operation. Scoped
  source audit finds no named network/process primitives in d4x; reviewed the
  test socket denial, lock/dependency inventory, Git exclusions and checkpoint
  limits. Documented these checks' boundaries instead of asserting OS isolation.
- Operational data must use local non-synchronized storage. The development
  checkout is under a OneDrive-named path; actual sync/radio state is unknown.
  No host settings, radios or user data changed. Future real sensor retention,
  OS traffic isolation, dependency/runtime audit and integrated TRA-96 testing
  remain required. TRA-35 stays In Progress under its original acceptance
  criteria; no completed prerequisite is inferred for TRA-82.
- Fresh-process import probe: all18 d4x modules imported with socket/connection/
  DNS hooks blocked before import, zero attempted hook calls. Inspected pinned
  Gymnasium/Farama notification import (static messages), recorded runtime
  dependency versions and native/optional-feature audit limits. Ruff check and
  whole-tree format pass (83 files); uv initially failed to persist interpreter
  cache inside the sandbox, so checks used the existing .venv executables
  directly without provisioning, network use or dependency changes.

## 2026-11-26 — Temporal synchronization protocol
- Published privacy policy as PR #12 /0b92682 (TRA-35 remains In Progress;
  OS/traffic/radio acceptance pending). Its branch is preserved independently.
- Start TRA-50 from the accepted TRA-45 planar IMU/TRA-44 observation contract.
  Linear's last verified dependency state unblocks it, but the connector still
  fails and no new tracker status is claimed. Branch `tra-50-temporal-fusion`
  starts at8906adc/PR #11; privacy PR #12 is not a code prerequisite.
- Freeze ADR0016 and fusion.toml before implementation or outcomes: five-channel
  causal composition, bounded latest-capture storage, measured capture ages,
  stale/missing masks, ordering/schema guards and explicit recovery. Four actual
  simulator episode replays, known multirate/delay/dropout faults, independent
  last-delivered hold control and two byte-identical runs required. Use only
  already spent scenes20000/20001; no new learning or hardware claim.

- Protocol6810328 published before implementation/outcomes. Added a single-clock
  latest-capture synchronizer with atomic schema/order checks, delayed-old capture
  rejection, stable masked output, actual ages/skew and five-channel bounded
  storage. No old Frame/producer/learner API or archived result changed.
- Focused11 tests pass (4.34s); full suite172 passes (931.92s) with Python
  socket/connection/DNS hooks denied. Ruff lint/format and strict mypy39 source
  files pass. These are Python-level network checks, not OS/native isolation.
- Four episodes,800 source/aligned frames,2760 deliveries: baseline208 stale-valid
  channel/tick pairs and4 capture regressions; aligned0 freshness/mask violations
  and0 valid-capture regressions. Four delayed-old captures ignored; gyro recovers
  at step100 every episode. Maximum skew400ms is retained, not compensated.
- Six byte-identical artifacts/run,5,114,666 bytes each. Full/focused runs also
  match. Verified26 working/staged source/protocol/lock/test hashes and every raw
  artifact hash. Compact evidence experiments/session-15-fusion; raw traces stay
  ignored in session-15-fusion-full-checks/test_full_frozen_fault_replay_0.
- Analytical timeline checks confirm49 stale gyro ticks,2 stale range ticks,
  startup masks, partial/missing components and recovery per episode. An initial
  helper required five statistical seeds; fixed local validation before motion
  collection, preserving the frozen two-scene protocol and previous validator.
- Independent reuse/simplification/efficiency reviews clean. Altitude review
  derives tick validation from Config.dt_s rather than a separate clock constant;
  independent correctness review approves the final source. PR #12 privacy
  CI45786186005 passed161 tests (143.93s); TRA-35 stays open for OS/traffic/radio
  acceptance. Linear still reports missing tools, so tracker sync is pending.
- Faults affect channel delivery after source generation. Upstream IMU and its
  derived yaw remain active: this is not physical whole-IMU failure/dependency
  propagation validation. No controller, learning improvement, physical timing,
  clock-drift or flight-safety claim. All previous failed scientific gates remain.
- Fusion API example executed with all three Python socket hooks blocked, zero
  attempts; 29 local Markdown links resolve and all three compact JSON files parse.
  Final documentation format/check passes (88 files). No new dependency.

## 2026-11-26 — Observable-state aliasing protocol
- PR #13 atd929195 passed CI45794222198:172 tests (74.65s), Ruff88 files and
  strict mypy39 files. Local172 passed (931.92s), reviewed source/evidence and
  published API/protocol/results. TRA-50 simulation gates pass; Linear status
  sync stays pending because tools report not found. No major PR merged.
- Continue existing TRA-55 from accepted TRA-53, following ADR0006's still-open
  broader boundary. Branch tra-55-observation-aliasing starts at PR #13. Freeze
  ADR0017/aliasing.toml before physical-simulator fixture generation/outcomes.
- Five designed pairs test identical observable input/action with differing next
  ranges. Exact finite-population controls separate representation aliasing from
  known bounded added noise. Conditional-mean/hidden-world oracles are audit-only;
  no trained predictor, reward loop, policy improvement or physical claim. No
  procedural holdout scene is consumed and reserve100--104 remains untouched.
- Implemented the unchanged-physics counterfactual diagnostic after protocol
  freeze6e9ae0d. Five pairs/ten one-step transitions have byte-identical current
  packets/features and accepted equal commands; central next ranges differ~0.55m.
  No collision/clipping. Pose/map/world labels stay in audit, not observable keys.
- Exact four-point populations give aliasing MSE floor~0.025208333m2 (three-range
  average), plus0.0003m2 for known +/-0.03m central noise. Minimum95% L-infinity
  radius~0.275/0.305m; best possible0.2m-radius coverage50% in these populations.
  Conditional-mean and hidden-world controls are oracles, not learned models.
- Nine focused tests pass (0.37s), including two complete offline runs, independent
  numeric identities and an identical-world negative control. Ruff lint/format91
  files and strict mypy41 files pass. Three byte-identical artifacts/run45,302B;
  earlier/final pairs/report also match after finite-noise bound validation.
  Verified26 working/staged source/protocol/lock/test hashes and artifact hashes.
- All four cleanup angles complete; independent correctness review approves.
  Complete small synthetic pairs/report/manifest/verification in session-16-aliasing.
  These are manual state/map interventions, not holdout/frequency estimates or a
  standard-reset reachability proof. Broader TRA-55 noise-aware learning/reward
  remains unpassed. Prior negative studies/physical gates unchanged; no new
  natural-scene evaluation block consumed. Linear synchronization still pending.
- Executed the documented uv --offline --frozen CLI in a fresh directory; all
  three artifacts match the tested replay hashes. 28 local Markdown links
  resolve and all four evidence JSON files parse. Final documentation format
  check passes (92 files). Full regression CI follows publication; no fresh
  Windows-wide rerun was needed after the unchanged172-test parent passed.

## 2026-11-26 — Scientific checkpoint and integration handoff
- PR #14 at8ef8215 passed full CI45799538400:181 tests (72.85s), Ruff92 files and
  strict mypy41 files; results linked in its body. Scientific source/data remain
  unchanged after publication. PR #12/13 also have verified green CI; all remain
  open for integration rather than silently merging major changes.
- Updated the conceptual roadmap with measured strengths/limits and next research
  order. Preserve all original gates and actual Linear dependencies; no phase or
  physical milestone closed. Pose/map interventions prove conditional ambiguity,
  not its frequency in natural scenes or standard-reset reachability.
- Recovered Linear traceability through its dedicated signed-in browser tab after
  connector failures. Verified final CI/acceptance comments on TRA-54 and TRA-50;
  both now Done for their functional/simulation scope. TRA-35/55 received PR12/14
  evidence and retain In Progress; OS/radio isolation and noise-aware learning are
  not passed. No account, radio or synchronization settings changed.
- TRA-54 completion removed the blocker on TRA-88. Inspected its actual criteria
  and relations, moved it to In Progress and recorded the minimal format scope
  before implementation. Reuse checkpoint/Frame v1, bound local telemetry, reject
  unsupported/corrupt/incomplete data. System boot recovery remains TRA-90.

## 2026-11-26 — TRA-88 local memory and telemetry formats
- Started from actual TRA-54 Done dependency; inspected criteria/relations in
  Linear, marked TRA-88 In Progress, recorded scope before implementation.
  Protocol f33e5e7 was pushed before source/outcomes. This is a storage contract,
  not a new learner or a physical/boot guarantee.
- Reused unchanged Memory/Frame v1. Added create-only telemetry bundle v1 with
  manifest-last seal, 1MiB per data file, 256 frames/records and4KiB manifest.
  Explicit IMU JSONL projection preserves source hash/Frames and drops actions,
  policy/scene/audit. Reject unknown versions, corruption, incomplete writes,
  ordering/cursor mismatch and exceeded quotas. No new dependency.
- 23 initial cases passed1.84s. Final owner checks:55 pass1.57s, one unchanged
  full memory study excluded locally; parent d055f84 passed181 CI tests75.94s.
  Ruff97/mypy43 pass. Executed documented API under pre-import network denial;
  exact telemetry/state/recall recovery. Two IMU migrations produce identical
  three-file bundles4,393B, source5,270B unchanged,26 source/lock/test hashes.
- Four cleanup angles and independent correctness review complete. Reproduced
  eager-consumption defect before correction; incremental validation now consumes
  only first overflowing Frame. Checkpoint quota validated before directory
  creation. Retain owner reload validation rather than duplicate its parser.
- Session17 records limits/evidence. No fsync/power-cut durability, joules/RAM,
  OS/radio privacy or safe boot claim. Incomplete directories remain rejected,
  not erased/repaired. TRA-90 needs its own acceptance. Publish PR and full CI
  before accepting TRA-88; no major PR automatically merged.

## 2026-11-26 — TRA-88 accepted; TRA-55 paired progress signal
- PR15/f79ea50 passed full CI45866962458:204 tests144.94s, Ruff97/mypy43.
  Linked PR/CI in Linear, recorded scope and moved TRA-88 to Done. Its format
  contract is accepted; boot/physical durability is not. Major PR remains open.
- Returned to high-priority TRA-55 (TRA-53 Done). Pushed frozen ADR0019/protocol
  8b55f75 before source, sampling or outcomes. Fitted conditional means from
  measurements only; independent validation after predictions fixed. Paired
  loss-improvement LCB uses bounded iid assumptions anddelta0.05/300. Exact mean
  and risks stay labelled audit controls. No physical-noise classifier/RL claim.
- Reused five ADR0017 populations, five RNG seeds, training4/16/64, validation512.
  All300 observed bounds respect exact gains. Persistence certificates49/50,
  50/50,50/50 by training prefix; mean-oracle certificates0/150 despite positive
  residual floor. Frozen gate passes; broader TRA-55 remains In Progress.
- Initial19 tests pass2.28s; final31 progress/aliasing tests pass2.27s. Ruff102
  and strict mypy45 pass. Four raw artifacts2,214,617B/run identical twice and
  against documented uv offline CLI; earlier/final nonmanifest data unchanged.
  Independent arithmetic/cube-corner oracles, source/seed drift and domain guards.
- All four cleanup angles and independent static mathematics/protocol review
  complete. Reproduced missing frozen-seed guard (expected DID NOT RAISE failure)
  before fixing; final rejection precedes output. Hoisted invariant risks without
  cache/framework. No new dependency or natural holdout/reserve consumed.
- Record session18 provenance/assumptions and publish PR/CI. Actual curiosity
  reward-loop integration, stationarity under embodied control, transfer and
  physical/offline OS acceptance still need evidence. No major merge automatic.

## 2026-11-26 — Reviewable integration checkpoint
- PR16/b03cb2a passed complete CI45868753351:226 tests101.66s, Ruff102/mypy45;
  linked exact-head evidence in GitHub/Linear. TRA-55 remains In Progress.
- Refreshed all78 Linear issues/priorities/statuses;18 Done,11 In Progress,
  49 Backlog after parent TRA-29 entered In Progress for accepted TRA-88.
  No epic closed or task recreated. Updated stale tracker wording in PR12/13.
- Prepared a separate integration branch from freshly fetched main462aa3e;
  includes PR5--16 line plus parallel privacy PR12. Preserved both LOG append
  histories in its only conflict. All68 source/test/protocol/lock files remain
  byte-identical to PR16; scientific artifacts/results unchanged.
- docs/integration-2026-11-26.md maps every included PR to its Linear acceptance
  and limitations. Publish a reviewable integration PR and verify combined CI.
  Main and all individual major PRs remain unmerged; AGENTS.md requires explicit
  authorization before integrating this major change. No physical claims added.
- Executed the policy's fresh-process pre-import probe over all23 integrated
  modules:0 socket/connection/DNS attempts. Scoped primitive search exits1 with
  no matches. Appended measured refresh while preserving historical18-module
  baseline. No OS/radio/privacy acceptance promoted. Runtime inventory unchanged.
- Published draft integration PR17 at6fd9ace, preserving all12 PR heads as
  ancestors. Main remains462aa3e; worktree clean. Combined CI45869612923 passed
  all226 tests145.84s, Ruff104/mypy45. Added this documentation-only closeout;
  final-head CI is linked in PR17. PR15/16 and all Linear results are synchronized.
  Explicit approval is still needed to integrate the major change into main.

## 2026-11-27 — TRA-55 progress-selected practice under feedback noise
- Published ADR0023 at 8eb56b3 before code and observations. Controlled scalar
  competence noise only; fixed 400 attempts and five paired training seeds.
- Two offline runs matched artifact hashes. Progress success 31.39% versus
  uniform 32.15% both clean and noisy; frozen gate fails. Broader TRA-55 open.
- Focused feedback, legacy behavior and uniform invariance tests passed; source
  provenance and limits are in experiments/session-23-practice/RESULTS.md.
- Follow-up: removed lint suppressions and corrected CI formatting; whole-tree
  Ruff and format checks pass, strict mypy 47 files, focused tests 25 passed.
  Two final-source offline replays match each other and all 23 original artifacts
  (57,494,263 bytes). Uniform models match; progress allocation changes in 3/5
  seeds. Portable manifest pins final source and canonical LF ADR.
# 2026-11-27 — TRA-55 coupled progress isolation

ADR0025 was frozen in 2e74678 before implementation and outcomes. Paired
800-attempt clean practice used 320 warmup and 480 subsequent attempts per
model, shared selection and motor draws, and disjoint scenes. Across five seeds,
progress diverted 46 choices but did not meet the benefit gate: paired success
differences were -0.0062893, 0, -0.0188679, 0, -0.0125786. Two offline runs
matched byte-for-byte; see `experiments/session-21-coupled/RESULTS.md` and
manifest. Focused tests: 26 passed; Ruff, formatting and mypy passed. Simulation
alone does not validate physical safety or complete TRA-55. Next: review this
negative result and its limited population before considering another protocol.
After integrating PR21's base, two final-source offline replays matched each
other and all original scientific artifacts; the manifest pins final sources.


## 2026-11-27 — TRA-46 compact planar depth
- Verified integration PR17 final 2239fd1 CI45870267327: 226 tests104.37s,
  Ruff104 and mypy45. Synchronized GitHub/Linear. The draft awaits integration
  approval. TRA-90 still depends on incomplete TRA-34. TRA-44 Done unblocks TRA-46.
- Pushed ADR0020 at9dd83cd before implementation and outcomes. Reused the
  existing simulator ray intersection and Frame v1. Encoded 17 angles as 9
  normalized samples with explicit null masks and calibration tied to range.
- The same nominal-turn interpolation gave MSE0.07182608 / 0.00064890 /
  0.00027796m² at 3 / 9 / 17 rays. Compact improves 99.10%, wins20/20 scenes,
  and separates5/5 prior designed aliasing pairs with the same accepted command.
  Both frozen simulation gates pass. Scenes24000–24019 spent, reserve untouched.
- Comparative source, replay and artifact evidence is in session-19-depth.
  Host-only scan+encode median148.58µs/call, highest batch mean171.80µs/call
  across7x1000 after100 warmups. No GPU or runtime dependency added. TRA-46
  remains In Progress for RGB, actual latency/power and deployment evidence.
- Final focused offline checks: 51 passed13.47s, strict mypy47 and Ruff lint.
  Four deterministic artifacts 292,251B/run match both test runs and the
  documented CLI. Canonical LF ADR hash matches Git. Review retained 17 total
  scan rays, preserved recorded baseline inputs and stored per-world actions.
- PR18 at3e6a42e passed full CI45976034686:235 tests102.05s, Ruff108 and mypy47.
  Linked exact CI and limits in GitHub/Linear. TRA-46 remains In Progress.

## 2026-11-27 — TRA-56 causal turn selection
- Published frozen ADR0021/cc1598a before coding or measuring. TRA-53 Done;
  stacked on TRA-46 PR18's passing simulated profile contract. Only initial
  Frame/profile and nominal command model enter selection. The exhaustive
  simulator oracle runs after all choices are fixed.
- 20 fresh seeds25000–25019, 60 goals, 27 candidate plans/scene; 1,620 accepted
  steps without contact or translation. Compact9 goal MAE0.254379m versus
  legacy3 0.316558m and raw17 0.252566m. Improvement19.64%, wins12/20; fails
  the frozen20% gate. Oracle error exceeds0.10m in40/60 queries. Seeds spent.
- 29 targeted offline tests pass1.02s, Ruff and strict mypy49 pass. Three
  artifacts 269,067B/run match two test runs and documented CLI. Independent
  causality/protocol review approved; no data changed after cleanup. Frozen
  source hashes and results in session-20-planning. No thresholds tuned.
- Broader TRA-56 and its prior confidence gate stay open. TRA-57 is blocked.

## 2026-11-27 — TRA-56 turn and advance
- Froze ADR0022 at e1a5911 before implementation or evaluation. Same three-step
  budget, initial compact9 profile and goals; simulator audit follows all choices.
- 20 scenes 26000–26019: turn-only 19/60 successes, turn-plus-advance 29/60;
  safe ceilings 19 and 29. Advance won 10/20 scenes, below the required 12:
  frozen utility gate fails. No selected-plan incidents; 3,840 audited steps.
- Ten focused tests passed, strict mypy and Ruff passed. Three artifacts matched
  an independent replay byte for byte. Results and limitations are recorded in
  session-21-movement. TRA-56 and all physical gates remain open.

## 2026-11-27 — TRA-56 multi-length advance

- Frozen and pushed ADR 0024 (813e729) before evaluation. Compared the existing
  three-step action set with the same set plus (0.90, 0.90), offline only.
- On paired scenes 28000–28019, selected successes and safe ceilings were 25/60
  versus 29/60; 4/20 scene wins and zero selected incidents. The frozen gate
  fails. Both complete candidate audits matched byte for byte; see
  `experiments/session-22-multi-length/RESULTS.md`. Original reserve untouched.
- Focused prediction tests, whole-tree Ruff, formatting and mypy passed. No
  physical safety or navigation claim follows. Broader TRA-56 remains open.

## 2026-11-27 — TRA-56 closed-loop replanning

- ADR 0026 frozen/pushed as 9b41088 before evaluation; reused the original
  0.45 advance and turns after ADR 0024's longer advance failed its gate.
- Fixed versus replan successes: ideal 27/60 vs 27/60, noisy 27/60 vs 27/60,
  missing 8/60 vs 10/60. Ideal scene wins 0/20, so the frozen gate fails;
  zero selected incidents in all conditions. Two runs matched byte for byte.
  See `experiments/session-23-replanning/RESULTS.md` for fallback counts and
  evidence. Seeds 28300–28319 spent; original reserve untouched.
- Whole-tree Ruff, format, mypy and focused tests passed. Simulator results do
  not demonstrate physical safety or navigation; TRA-56 remains open.

## 2026-11-27 — Reserve shifted scenes for TRA-57
- Reserved seeds 28400–28439 in ADR0027, with paired nominal, geometry,
  sensor-noise/missing, and combined conditions. Fixed query scope, success,
  incident and robustness thresholds before any observations.
- No simulation, fitting, tuning or inspection used this block. Execution
  remains gated on TRA-56 acceptance and a frozen candidate/reference.

## 2026-11-27 - Integrate simulation experiment results

- Merged PR20, PR22 and PR25 in movement dependency order, then PR21 and
  PR24 for practice and progress isolation. Combined main at fd848b1.
- TRA-55 and TRA-56 remain open against their published criteria. Keep
  the TRA-57 evaluation block sealed until TRA-56 is accepted.

## 2026-11-27 — TRA-46 added range action disambiguation

- Froze ADR0030 at `cafe44b` before implementation or outcomes; root published
  the exact protocol commit. Used only synthetic paired layouts 28600–28619.
- All 20 compact9 pairs matched exactly. The +5.625-degree sample separated
  two worlds with distinct unique one-step oracle actions in every pair. Fixed
  augmented rule scored 40/40 worlds and 0.000m mean regret; compact9-only
  constant baseline scored 20/40 and 0.56075m. All pre-registered gates passed.
- One offline replay test passed; replay artifacts were byte-identical.
  Ruff check/format and strict mypy on changed files passed. Full evidence and
  hashes: `experiments/session-24-added-range/RESULTS.md`. These constructed
  cases do not estimate natural-scene frequency or validate physical sensing.
- TRA-46 remains open for physical camera, power and domain evidence.

## 2026-11-27 — TRA-56 paired safe reachability

- Published frozen ADR0029 as ab3c6ca before implementation or evaluation.
- Paired fresh scenes 28500–28519: safe ceilings 22/60 baseline and 27/60 with long advance and forward arcs; 5/20 scene wins. The required +6 and 12/20 gate fails. 20,580 audited steps, zero candidate incidents.
- Two offline replays matched in full; focused tests 6 passed, Ruff and mypy passed. Evidence and hashes: `experiments/session-24-reachability/RESULTS.md`. Conditional causal evaluation was not run; TRA-56 remains open.

## 2026-11-27 — Session 24: controlled noise discrimination (TRA-55)
- Protocol ADR 0028 published as `2dcc9ac` before collection. Twenty fresh
  matched simulator scenes, synthetic noise and independent train/test draws.
- Gate failed: mismatch 0/20, oracle-noise 0/20; zero bound violations. Minimum
  normalized noise-floor MSE 0.000225. Mean exact mismatch gain 0.001903 versus
  mean bound radius 0.006030; the frozen test lacked sensitivity at expected
  gain. No selection phase, physical claim or TRA-55 closure.
- Two offline runs matched all artifact hashes; focused tests 24 passed, Ruff
  and mypy passed. Details, evidence, limitations and reproduction in
  `experiments/session-24-noise-discrimination/RESULTS.md`.
- Next: independent design work on sensitivity and deployable empirical
  controls; no retuning against these spent scenes.

## 2026-11-28 — Session 25: bounded-noise sensitivity (TRA-55)
- ADR 0031 frozen and pushed at `b13e8b6` before implementation/data; fresh
  ordinary scenes 28800--28819, paired 128 train / 512 test draws.
- Primary gate passed 20/20 artificial mismatch and 0/20 oracle controls;
  full-cube control 0/20 and 0/20; 0/40 exact-gain bound violations, no
  collisions. Two network-disabled runs matched artifact bytes. Session 24's
  failed result is retained. Evidence: `experiments/session-25-noise-sensitivity/`.
- Focused tests 26 passed; Ruff and mypy passed. This result depends on
  privileged initialization and known bounded synthetic support; no operational
  goal selector, hardware, home deployment or physical safety claim follows.
  Next: independently validate observable initialization and support before
  realistic equal-budget goal-selection tests.

## 2026-11-28 — TRA-56 four-step safe reachability

- Frozen ADR0032 pushed as `86c1f1d` before code or evaluation. Fresh scenes 28900–28919: three-step safe ceiling 30/60, four-step 38/60, +8 but only 7/20 scene wins against the required 12/20. Gate failed; no causal test.
- Zero incidents in 6,860 unique prefixes and 48,020 full candidates; 192,080 actual simulator steps per full run. All endpoints capped at 2 m in 2/20 scenes at three steps and 0/20 at four steps; this diagnostic does not attribute all misses.
- Two final offline runs matched all hashes. Focused tests 9 passed; Ruff and mypy passed. Complete compressed candidate evidence, reproduction and limitations: `experiments/session-25-four-step/RESULTS.md`. No physical or policy claim; TRA-56 remains open.

## 2026-11-28 — TRA-46 natural added-range utility

Frozen ADR 0033 at 0a2fc1f before data. Evaluated 240 paired natural resets and fixed adjacent-pair alias diagnostic; compact10 gain 0.000724 m, wins/losses/ties 1/0/239, so the prespecified utility gate fails. Eligible aliases 1/120, distinct-oracle 0/1; no inference of general prevalence. Two offline replays matched byte for byte; focused test 1 passed, Ruff and mypy passed. Evidence: experiments/session-25-natural-range. Physical sensing and safety remain unvalidated; next work should address the negative result before broader claims.

## 2026-11-28 — TRA-55 observable progress sensitivity

ADR 0034 was published in advance at `6853a0c`. On fresh GroundEnv seeds 29500--29519, the observable one-reading old predictor and 128-reading refined predictor were evaluated with 65,536 paired independent noisy observations per scene using the existing full-cube certificate. The preregistered gate failed: empirical 10/20, positive 20/20, identity 0/20. Exact retrospective audit found 20/20 empirical gains, zero false positives and zero bound violations. Two offline replays matched byte-for-byte; 25 focused tests passed, Ruff and mypy passed. Session-26 evidence records moments, hashes, exact audit and reconstruction. This fixed-state synthetic study does not demonstrate operational goal selection or hardware safety. Next: investigate sensitivity and practical observation budgets under a separately preregistered design, without retuning this result.

## 2026-11-28 — TRA-61 context-conditioned effect transfer
- Froze and published ADR0036 on the exact `93ceea9` base before implementation
  or outcomes (`c6b6852`). Compared contextual, context-blind, and grouped
  TRAIN-context-shuffled selection of six frozen effects across 20 independent
  TEST scenes.
- The preregistered gate passed: contextual error 0.565623 versus blind
  0.768513 (26.40% lower), 18/20 scene wins, and zero selected incidents;
  shuffled control error 0.802674 and did not clear its gate. Secondary success
  at component error <=0.15: 26/120 contextual, 19/120 blind, 20/120 shuffled.
- Two Python socket/DNS-denied replays matched byte-for-byte across all eight
  artifacts. Independent replay counts are separated: 140 auditor plus 360
  committed selector TEST executions (840 + 2,160 steps), with 140 TRAIN
  executions (840 steps). Raw replays remain ignored pending review.
- Focused contracts: 3 tests pass; Ruff and strict mypy pass on changed source.
  Evidence: `experiments/session-27-contextual-effects/RESULTS.md`. This is a
  bounded simulator effect-matching result, not a learned useful skill, physical
  transfer, or safety validation.

## 2026-11-28 — TRA-55 session 27: paired empirical Bernstein

Preregistered ADR 0035 at 416a6d2 before new code/data; two offline replays matched. Fresh synthetic fixed-state measurements passed the specified sensitivity gate: forward 19/20, positive 20/20, identity and reverse 0, versus Hoeffding forward 0/20; audited false positives and bound violations 0. ADR 0034's 10/20 failure is preserved. See `experiments/session-27-empirical-bernstein/RESULTS.md` for assumptions, hashes and reproduction. This is not operational goal selection or physical validation. Focused tests (3 passed), Ruff and mypy passed; full pytest running; next independently review the frozen evidence before publication.

## 2026-11-28 — TRA-55 moving episode prediction

ADR0037 preregistered and pushed as `003ddd7`. On 256 train and 8,192 test episodes, trained prediction improved paired MSE by 2.153%, below the frozen 5% gate; LCB was positive under the stated episode-IID assumption. Zero collisions or early terminations, all actions accepted. Two offline replays matched; 14 focused tests, Ruff and mypy passed. See `experiments/session-28-episode-progress/RESULTS.md` for scope, evidence and assumptions. TRA-55 remains open; no operational or physical claim.

## 2026-11-28 — TRA-61 geometry transfer

ADR 0039 preregistered and pushed at `83214ca` before implementation/data. The fixed 6 m TRAIN to 8 m TEST experiment passed its gate: 27.07% lower contextual error, 39/40 paired scene wins, no selected incidents; shuffled control did not clear both error criteria. Two socket/DNS-denied replays matched all eight artifacts and remain ignored pending review. Original protocol choices reproduced exactly. Four focused tests, Ruff and whole-repository strict mypy passed. See `experiments/session-28-geometry-transfer/RESULTS.md`. Scope is fixed simulated effect matching, not a learned policy or physical validation.

## 2026-11-28 — TRA-55 state-conditioned episodes

ADR 0038 was published before data at 516f60a. The fixed synthetic test passed its narrow gate: 5.3167% gain versus persistence and positive multiplicity-adjusted episode-level bounds against persistence and pooled correction. Two offline runs matched; focused pytest 2 passed, Ruff passed, whole-repository mypy 80 files passed. See `experiments/session-29-state-conditioned/RESULTS.md` for incidents, assumptions and hashes. IID conditional modeling and fixed simulated conditions limit the claim; TRA-55 remains open for broader acceptance and no hardware conclusion follows. Next: independent review.

## 2026-11-28 — TRA-56 causal fourth-action comparison

ADR0040 was frozen and pushed as `e8c4b4f` before outcomes. On 20 fresh scenes, all three matched arms achieved 32/60 successes and zero incidents; conditional versus no-op gained 0 with 0/20 scene wins, so the gate fails. Conditional repeated once versus 20 unconditional repetitions; no selective success advantage established. Two socket/DNS-denied runs matched bytes. Focused tests 6 passed, Ruff passed. See `experiments/session-30-fourth-action/RESULTS.md` for limits, hashes and reproduction. TRA-56 remains open; TRA-57 remains sealed; no hardware claim.

## 2026-11-30 — TRA-61 experience command bank pilot

ADR0042 was published at `6d33a01` before implementation or outcomes; code was frozen
at `3911b2d`. The contextual experience bank had mean error 0.566831 versus RICH
0.536620, winning 6/20 scenes with zero selected incidents in either arm. The frozen
10% and 16/20 gate fails. Two socket/DNS-denied replays matched all 10 artifacts.
Focused tests 6 passed, Ruff check and full mypy passed; whole-tree Ruff format finds
an existing missing final newline in the session-28 offline replay. Details, controls,
hashes, provenance and limitations: `experiments/session-29-experience-bank/RESULTS.md`.
TRA-61 remains open; no physical or reusable-skill claim follows.

## 2026-11-30 — TRA-35 locked runtime without network routes

- Archived the exact tested commit in a private WSL tmpfs directory and prepared
  its Python 3.12.10 environment from the original lockfile. The isolated
  namespace had only a down loopback interface and empty IPv4/IPv6 route tables.
- Checked Gymnasium/core parity and local persistence with the frozen environment.
  The two targeted pytest files passed all 28 tests in 1.37 s. Commands, versions
  and SHA-256 evidence are recorded in [the offline policy](docs/privacy-offline.md#locked-wsl-runtime-validation--2026-11-30).
- Pending: TRA-35 remains In Progress. Inspect traffic, OS services, storage
  controls and radios on the target platform before deployment acceptance.

## 2026-11-30 — TRA-55 predictive goal-selection pilot

ADR0041 preregistered and pushed at b86fca6 before data. The disjoint real-trajectory calibration passed (99.9625% supported, 4.3174% lower paired MSE than persistence). The equal-budget five-seed selection pilot failed its policy gate: mean held-out success difference +0.02152 versus the required +0.05, four positive seeds and 1,693 diversions. Every arm committed 16,000 ticks and 800 updates; simulated collision steps are reported. The frozen comparison remains negative; TRA-55 stays open. See `experiments/session-30-predictive-selection/RESULTS.md` for protocol, limits and reproduction.

## 2026-12-01 — TRA-56 planner headroom diagnostic

ADR0044 published as `8bc0939` before implementation/data. Chosen and safe-oracle successes were both 33/60, with zero recoverable misses and zero incidents; 27 queries had no safe successful plan. Mean paired error gap was 0.001311 m, below the material screen, which failed. Two socket/DNS-denied canonical runs matched byte-for-byte; focused pytest 1 passed, Ruff check/format and whole configured mypy passed. See `experiments/session-31-planner-headroom/RESULTS.md`. TRA-56 remains open; no TRA-57 or physical safety conclusion.

## 2026-12-01 — TRA-55 moving trajectory noise diagnostic

ADR0043 final preregistration published as `8d83020` before implementation/data. Gate failed: observed positive 17/25, clean positive 19/25, noise-only false alarms 6/25, identity 0/25. Two socket/DNS-denied replays matched all artifacts; no simulated collisions. A manufactured equal-risk null and bounded heteroscedastic noise limit inference; TRA-55 remains open. See `experiments/session-31-moving-noise/RESULTS.md` for records, limitations, and reproduction. Any follow-up requires independent design and approval.

## 2026-12-01 — TRA-61 experience diversity (ADR 0045)

Preregistered `eb32cd1` before implementation. From 21 learner-executed eligible commands, diversity versus three same-pool random banks had mean error 0.622140 versus 0.634358, improvement 1.926%, 14/20 paired scene wins; the 10% and 16/20 gate failed. Zero incidents; RICH secondary 0.631957. Two offline runs matched all 11 artifacts. Focused tests 8 passed, Ruff lint and changed-file formatting passed, configured mypy 88 files passed; full-tree Ruff format flags a pre-existing prior replay missing final newline. See session 31 for hashes, provenance and limits. TRA-61 remains open; no physical claim.

## 2026-12-01 — TRA-35 isolated syscall trace

On source 7ff9367, two separately located offline WSL runs each passed 14
simulation and checkpoint cases. Kernel network tracing recorded zero network
syscalls in either process tree; a separate loopback connection control was
observed failing with ENETUNREACH. See docs/privacy-offline.md for versions,
namespace checks, exact recipe and scope. This is bounded simulation evidence;
target OS services, physical radios and actual traffic remain unverified.
TRA-35 remains open. Next: test those deployment conditions independently.

## 2026-12-01 — TRA-56 movement-gap diagnostic

Post-hoc ADR 0048 classifies the 27 ADR 0044 failures from retained, spent development data; all lack a safe successful candidate. No new scenes or policy were run. The same-bank ranking cannot recover these recorded misses; a distinct observable mechanism and independent preregistration are needed before another causal test. Raw evidence remains ignored locally; see ADR for its SHA, reproduction and limits.

## 2026-12-01 — TRA-34 watchdog reference

ADR 0046 was published before implementation as `6ff9a62`. A deterministic reference models default stop, emergency/invalid input and missing/frozen heartbeat latch, fault precedence, and explicit healthy rearm without stale command reuse. Two Python socket/DNS-denied scenario traces match SHA-256 `f3d27c0186e9e8345c945ac00dea0099b1a37aba9cd411676d2dff538155922f`. Focused tests: 4 passed. Details and reproduction: `experiments/session-32-watchdog/RESULTS.md`. The 100 ms deadline is hypothetical; physical independence and hardware acceptance remain unverified. Next: independent review and hardware-specific safety design.




## 2026-12-01 — TRA-55 moving-observation replication

ADR0050 preregistered a matched 1 vs 16 observation study; the replication gate failed (19/25 batch positives versus 20 required), despite null alarms falling from 8/25 to 0/25. Clean positives 20/25; identity 0/25. Two offline Python-network-denied replays matched canonical hashes. Focused pytest: 3 passed; Ruff on tracked source/tests and configured mypy passed. Results and limitations: `experiments/session-32-moving-replication/RESULTS.md`. No goal selection or physical inference; TRA-55 remains open.

## 2026-12-01 — TRA-34 host-process watchdog

ADR 0049 was preregistered at `f9c3af3` before execution. Separate spawned safety and policy processes tested blocked and exited policy children while the safety process held a nonzero mock command. Both final runs latched zero and required explicit healthy rearm; canonical traces matched SHA-256 `d7ce80dcd4e453dcd0f153d95d70053003341142b7124b2f5c05559978f0ca86`. Observed expiry ages 109–110 ms are host measurements, not guaranteed deadlines. Two initial harness attempts failed on post-rearm timing and are recorded in the results. Focused pytest 5 passed; whole-tree Ruff lint/format and configured mypy passed. See `experiments/session-33-watchdog-process/RESULTS.md`. No physical cutoff or hardware safety gate is established; TRA-34 remains open.

## 2026-12-01 — TRA-55 correlated readings

ADR0053 was published before implementation. In 25 fresh paired evaluation scenes, one reading and the perfectly correlated 16-reading control yielded 15 positives and five null alarms; independent 16 yielded 14 and zero. Clean positive gains were 18/25; every original screen failed. Two offline-denied replays matched byte-for-byte; focused tests (4), Ruff on d4x/tests and configured mypy passed. Full-tree Ruff flags preexisting untracked runs/tra55-offline.py, preserved untouched. See experiments/session-34-correlated-readings/RESULTS.md for hashes, commands and limitations. This extreme control does not validate partial correlation or physical sensors; TRA-55 remains open.

## 2026-12-01 — TRA-34 simulated operator rearm

ADR0051 was published as `5c71467` before implementation. A deterministic supervisor separates trusted operator rearm from policy commands and requires a separately supplied fresh same-session heartbeat; queued, stale, duplicate, wrong-provenance and old-session commands cannot become new output. Two Python-network-denied logical replays matched SHA-256 `b6877cd1820b901a306e4b055c5fb77b18d017a31f5b4e21e06d780628a4b903`; 7 focused tests, changed-file Ruff and configured mypy passed. See `experiments/session-34-operator-rearm/RESULTS.md`. This is not IPC authentication, a host-process demonstration or physical safety validation; TRA-34 remains open.

## 2026-12-01 — TRA-63 two-tick exploration burst

ADR0052 was published at c8aa4a7 before implementation or data. The gate failed in both curricula: 4/5 active seeds and 100%/98% coverage, but 41/76 calibrated contact steps (zero controls also 41/76). Matched-sigma full coverage was 78%/73%. Two full independent socket/DNS-denied runs matched 16 hashes; focused tests 11 passed, Ruff and mypy passed. See `experiments/session-34-exploration-burst/RESULTS.md` for controls, provenance and limits. TRA-63 remains open; no retuning or physical safety inference.

## 2026-12-01 — TRA-61 two-command sequences

Preregistered ADR 0054 at 2746ce8a8536b6e462b1cab9920490e0e96d608a before implementation and outcomes. Two offline-denied canonical replays matched byte-for-byte. The composed arm had mean held-out effect-target error 0.603164 versus 0.569126 repeated, winning 5/20 scenes; selected incidents were 0/120 in each arm. The >=10% and 16/20 gates failed; do not claim sequence learning or physical validation. Evidence, exact commands and limitations: `experiments/session-34-command-sequences/RESULTS.md`. Focused pytest: 6 passed; Ruff and mypy passed. Next: retain negative evidence and keep TRA-61 acceptance open.

## 2026-12-02 — TRA-34 supervised sensory reaching

ADR 0055 was published as 8e2535b before implementation; source/tests frozen as 14697ea before the independent block. The simulated reference gate passed: progress 30.323%, untrained 11.484%, random 12.129%, heuristic 2.581%, with 5/5 seed wins versus untrained; uniform 31.097% is descriptive. All ten regenerated memory hashes match session 08; two offline-denied runs matched all 12 artifacts. Development gate and 10 focused tests passed, Ruff and mypy passed. Contact episodes were 61/800 for progress; see `experiments/session-35-supervised-reaching/RESULTS.md` for all arms, denominators, hashes and limits. Logical timing and trusted-input simulation do not establish physical safety; TRA-34 remains open.

## 2026-12-02 — TRA-34 integrated queued-order regression

A deterministic known-scene regression applies supervisor output to GroundEnv across emitter loss, changed-payload duplicate, stale command after rearm and old-session command after restart. Held output continues only until its original lease expires; rejected orders do not extend it, and motion resumes only after trusted rearm and a fresh current-session command. Focused tests: 11 passed. This is a simulated contract regression, not physical safety validation; no nominal scenarios were rerun.

## 2026-12-02 — TRA-35 supervised offline trace attempt

Published ADR 0058 before measurement. Two isolated Linux attempts stopped on
the existing first model hash guard; no nominal evaluation was executed. The
positive control observed `ENETUNREACH` and the partial process-tree traces had
zero network syscalls. The first model differed numerically from the verified
Windows artifact; hashes, comparison and limits are in `docs/privacy-offline.md`.
No complete audit or deployment acceptance is claimed. Next: decide a separately
preregistered recovery without changing this negative result or the old gate.

## 2026-12-02 — TRA-35 Linux-native supervised replay

Published ADR 0059 as 50ec0cd before evaluation. Independently generated and
froze ten Linux model hashes, then ran the unchanged full pipeline twice with
those temporary expected hashes under kernel network tracing. Both completed,
with 12/12 files identical between runs and zero network syscalls per process
tree; a separate blocked connection control was observed. All twelve hashes
differed from Windows, while per-arm and per-seed summaries matched. The
original cross-platform digest check remains failed. Evidence and limits are in
`docs/privacy-offline.md`; TRA-35 remains open for target deployment checks.

## 2026-12-02 — TRA-63 preventive advance

ADR 0056 was published at `832228b19cd737b8f0b8168616b173e409566158`; source/tests frozen and published at `5c9ca9c3e0ce3c1dabc3a86c62e7cff1a9e3b33d` before nominal outcomes. Across 800 paired episodes, contact episodes fell 64 to 13 (79.6875%); stable success rose 291/790 to 297/790, with 60 intervened episodes and 448 forward-abstention ticks. No supervisor, zero or hold-motion violations; the fixed gate passes. Two Python-network-denied replays matched seven artifact hashes, five model hashes matched session 08, focused tests 13 passed, Ruff and mypy passed. See `experiments/session-36-preventive-advance/RESULTS.md` for matched counts, failed development test and limitations. This is ideal-ray simulation, not physical safety evidence; 13 guarded episodes still contacted.

## 2026-12-02 — TRA-46 contact-ray coverage

ADR 0057 published at `0e77f2668bd579b39e7b56f0f6632bc6bda6b2b5`; source frozen at `3d3ed23214379d8b7435f2cb1d719efd078124d7`. On 20 held-out scenes, both three and nine ideal rays detected 40/40 first-contact intervals; gain 0 pp, so the +10 pp gate failed. False interventions were 149/3001 and 150/3001, both under the common 5% cap; 0/0/20 scene wins/losses/ties. Two Python-network-denied replays matched all four hashes. Three focused tests, Ruff and mypy passed. Complete compact records, thresholds, hashes and limits: `experiments/session-36-contact-rays/RESULTS.md`. This fixed simulated trajectory study establishes no physical safety or active avoidance; TRA-46 remains open.

## 2026-12-03 — TRA-34 guarded observation loss

ADR 0062 was preregistered and published at `f5f4918b63b30ffc069695e33a46a7be1febd913`. The explicit logical-clock guard cancels positive advance for absent, stale, future or invalid range samples while preserving the original guard and watchdog. Known-scene integrated tests cover position, pose, zero and emitter loss with sensor recovery and trusted rearm; 15 focused tests passed, Ruff check/format and configured mypy passed. No nominal scenes were run. Simulation does not establish hardware safety; next test integrated transient interruptions and delays without retuning this contract.

## 2026-12-03 — TRA-46 residual guarded contact diagnostic

ADR 0061 was preregistered as `a3e4a3049bb67e181131e28be7ee8de45beee8b7`. All 13 previously recorded guarded contact episodes replayed exactly, with 138 contact ticks and zero interventions. All first contacts involved reverse commands; neither three nor nine front rays crossed 0.18 m at those ticks, nor did nine earlier in those trajectories. The 13 matched noncontact controls had zero crossings at matched ticks. Pre-contact geometry supports wall contact; this is post-hoc simulator evidence, not a policy or physical-safety test. Two Python-network-denied trace hashes match; three focused tests, changed-file Ruff and configured mypy passed. See `experiments/session-37-residual-contacts/RESULTS.md` for evidence and limitations. TRA-46 remains open.

## 2026-12-03 — TRA-63 guarded burst learning

ADR0060 published at `613318bde8c7f4cd1fa808f07f58cbad89958c24` and source frozen at `7e0bfe8c748c1582a5bb56bd0fa15efa9d33177c` before held-out evaluation. The gate failed: stable contact-free success 194/785 control versus 196/785 burst (+0.2548 pp; required +5 pp), 2/5 seed wins. Both arms trained 4,000 attempts of 40 ticks; 130 training contact episodes each but 563 versus 574 contact ticks. Both evaluation arms had 14 contact episodes and no zero, stop or hold-motion violations. Two offline-denied replays matched 23 canonical hashes; 9 focused tests, Ruff and mypy passed. See `experiments/session-37-guarded-burst-learning/RESULTS.md` for exact definitions, execution and limitations. TRA-63 remains open; no physical safety claim.

## 2026-12-03 — TRA-35 durable supervised replay

Published ADR 0063 at `940762b` before outcomes. Added a reusable command for
the exact archived pipeline and Linux digest overlay. Two full blocked-namespace
replays matched all 12 prior Linux hashes and recorded zero network syscalls;
the separate local connection control returned `ENETUNREACH`. Raw traces and
outputs persist in an ignored Windows directory. An initial setup failure and
the unchanged Windows digest failure are documented in `docs/privacy-offline.md`.
TRA-35 remains open pending target OS and physical radio checks.

## 2026-12-03 — TRA-34 range dropout robustness

ADR 0064 was published at a0bccfbb0a751baedc2d489619ca0a403c6d564f, source frozen at 2e38c00ad3421fc428a00de4746e09a9b0922c41 before held-out outcomes. Both preregistered gates failed: stable contact-free success clean 387/795, absent 287/795 (12.579 pp loss), held 334/795 (6.667 pp loss), exceeding the 5 pp limit. Seven reverse contact episodes per arm; no invalid-sample positive motion, watchdog or hold violations. Two independent Python-network-denied replays matched seven files; five model hashes matched session 08. Focused 17 tests, Ruff and mypy passed. Details, exposure, compressed episode archive and limitations: experiments/session-38-range-dropout/RESULTS.md. This tests guard input only, not full sensor failure or hardware safety. Next: independently design and preregister any robustness improvement; do not retune on these scenes.
