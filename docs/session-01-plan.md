# Session 01 contract and protocol — 2026-11-22

Status: implementation contract, fixed before the first benchmark. Owner: project
maintainer. Primary issue: TRA-31; supporting slice TRA-32, TRA-38, TRA-39,
TRA-41, TRA-42. Historical documents are preserved unchanged.

## Selection and dependency audit

All 78 live issues were fetched individually with blocking relations (10 epics,
68 children); see `linear-snapshot-2026-11-22.json`. All initially Backlog.
TRA-31 is the only unblocked child. Work starts with these requirements, then
implements prerequisites in order within one reviewable branch:
TRA-31 → TRA-38 → TRA-39 → TRA-41 → TRA-42; TRA-32 defines the protocol.
Tracker blockers remain until the work is accepted; preparing a dependent
artifact in this branch does not declare its upstream issue globally complete.

Audit result: 80 blocking edges, acyclic graph, 68/68 historical child mappings
and dependency sets match. Priorities differ from the conventional
P0→High/P1→Medium/P2→Low mapping in six cases: E01-07 is High; E02-01/E02-02
are Medium; E02-06/E08-05/E09-06 are Medium. Live priorities are retained.

The historical CSV is an input for reconciliation, never an import request.
Live Linear has High/Medium priorities rather than literal P0/P1/P2. Full live
descriptions are generic and refer to historical E identifiers; the more specific
PRD simulator acceptance criteria are retained as engineering checks.

## Requirements and falsifiable scope

| Requirement | Evidence required in this slice |
|---|---|
| Offline simulation | Standard-library runtime; execute benchmark with Python socket operations denied |
| Reproducibility | Fixed config/seeds, per-step logs, code/config hashes; rerun and compare artifacts |
| Embodiment | Differential wheel kinematics, finite radius, walls/circular obstacles, three distance rays, bounded energy |
| Controls | Random wheel actions and a sensor-only reactive heuristic, explicitly scripted baselines |
| Independent constraints | Action clipping, invalid-action stop, energy stop, immutable observations, terminal-state guard |
| Evaluation | Equal scenes/budgets, coverage, collision steps, distance and synthetic energy; paired seed results |
| Reviewability | Tests, type/lint checks, viewer, ADR, risk register, LOG, linked PR/Linear issues |

No learning, learned goals, world model, memory, sim-to-real accuracy or physical
safety is claimed. No hardware interfaces, radio control or flight implementation.
Simulator constraints are deterministic software checks, not an independent MCU,
watchdog or physical E-stop. Goal discovery and learning remain subsequent work.

## Frozen initial protocol

- Seeds 0,1,2,3,4; two policies; 400 steps maximum, 0.1 s per step.
- Same seeded scene, initial pose and energy for each policy. Independent policy
  and environment RNGs. Random actions persist for ten steps (1 s).
- Four circular obstacles in a 6 m square; robot radius 0.12 m; wheel base
  0.25 m; maximum wheel speed 0.6 m/s. Three range rays at -45,0,+45 degrees.
- Energy budget 60 synthetic J; power = 0.2 + 1.5*(|left|+|right|) synthetic W,
  where wheel speeds are m/s. This proxy is uncalibrated and not a battery model.
- Coverage = distinct 0.5 m grid cells touched by robot center / all 144 arena
  cells (including obstacles). This is a coarse coverage index, not a percentage
  of traversable area. Collision metric counts attempted contact steps, not
  distinct impacts; blocked motion consumes commanded energy.
- Report raw rows, means, sample standard deviations, paired heuristic-minus-
  random differences, and a descriptive 95% Student-t interval across 5 seeds.
  n=5 is exploratory, with no normality or significance claim. Never use time
  steps as independent replicates. No learned policy or H1–H5 test in this run.
- No tuning against these results. Seeds 100–104 are reserved for a later frozen
  comparison; they are not run here and not called a validated holdout.
- Refutation checks: analytic straight/turn motion, obstacle ray distances,
  collision containment including large dt, finite inputs, energy accounting,
  termination vs time truncation, isolation of hidden scene/pose from policies,
  exact rerun in the same Python/platform, artifact integrity and no sockets.

## Follow-up experiment required for learning claims

After the baseline is reviewed, collect transitions with explicit training/test
scene partitioning (TRA-52). Compare a small goal-conditioned learner to both
controls under equal interaction budgets; then compare uniform goal sampling
to competence-progress selection, frozen and reset learners. Retained goals,
unreachable goals, observation noise and a pure noise distractor must be separate
tests. Coverage alone cannot show competence, transfer or autotelia. Neural
encoders/GRUs require evidence that simpler state models fail first.

## Risk register / preliminary FMEA (TRA-33 remains open)

| Failure | Consequence | Current mitigation / evidence | Remaining gate and owner |
|---|---|---|---|
| Tunneling / point robot | False collision-free results | Finite disk, swept-segment checks with conservative curvature bound; analytic tests | Extend adversarial geometry tests; simulator maintainer |
| NaN or oversized action | Invalid state / limit bypass | Nonfinite rejection and saturation tests | Hardware command protocol / independent watchdog, TRA-34/81 |
| Energy exhausted | Motion after budget | Partial final step, terminal guard test | Actual battery, fuse, BMS, thermal/brownout testing, TRA-71 |
| Sensor blind spot | Contact despite heuristic | Three narrow ideal rays; log all contacts | Noise, dropout, latency and braking distance evaluation |
| Evaluation leakage | False learning claim | Policies receive range/energy only; truth stored in evaluator logs | Split training/selection/test seeds before learning |
| Wheels / rotors / falls / fire | Physical injury or damage | No device I/O, purchases or physical actuation | Contained bench, propellers removed, E-stop, physical FMEA signed by owner; TRA-33/36/75 |
| Network or privacy leakage | Nonlocal dependency / data export | No runtime network dependency; socket-denied experiment | Physical radio/traffic audit before deployment, TRA-35/96 |

G0 is NOT passed: physical FMEA, independent safety hardware and full multimodal
contracts are not validated. Acceptance of this software slice is not permission
to actuate a robot.
