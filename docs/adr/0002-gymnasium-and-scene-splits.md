# ADR 0002 — Gymnasium adapter and scene-disjoint transition data

2026-11-22. Status: accepted after final code review for the simulation/data slice;
TRA-43 / TRA-52. Owner authorized integration of PR #1 followed by PR #2.
Supersedes the Gymnasium deferral in ADR 0001 for this collection interface.

## Context and decision

The next scientific step needs an external observation/action contract and
reproducible data before a world-model or goal-conditioned learner. Keep the
analytic core, baseline runner and dynamics unchanged. Add a thin single-agent
Gymnasium adapter; PettingZoo is unnecessary for one robot. A separate dataset
command reuses the tested runner rather than duplicating simulator rollouts.

The baseline review corrected the identical policy/scene RNG streams using a
stable policy seed domain. The original results remain historical; the corrected
control is documented under `experiments/session-01-reviewed`.

## Gymnasium contract

- Use the actual [`Env` API](https://gymnasium.farama.org/api/env/) and official
  [`check_env`](https://gymnasium.farama.org/api/utils/#gymnasium.utils.env_checker.check_env).
  Tests validate the real adapter, without mocking Gymnasium.
- `Box(-1, 1, shape=(2,), float64)` wheel commands; five float64 observations in
  [0, 1]: normalized time, right/front/left ranges, energy. Tiny time rounding
  beyond the nominal horizon is capped at one. No pose, map or task goal.
- Reward is exactly zero. Adding coverage reward now would prescribe an
  exploration objective before the goal-learning protocol. This adapter alone
  is not a useful trained task and is not evidence of learning.
- Terminal depletion/invalid commands and time truncation retain the core's
  distinct flags. Wrong-shaped actions fail before state mutation; nonfinite
  commands stop through the core's existing deterministic guard. Finite
  oversized values are clipped by the core and reported in diagnostics.
- Explicit reset seed preserves the core's scene identity. `reset(seed=None)`
  draws the next scene seed from Gymnasium's continuing RNG. `info` contains
  diagnostics only and is excluded from learner features. No reset options,
  graphical Gym rendering or environment registration are needed yet.

Gymnasium/NumPy are locked dependencies of the development project. The core,
baseline runner and dataset code still import only the standard library, so
their plain-Python/offline operation remains possible after provisioning.

## Data and provenance contract

Freeze `experiments/dataset.toml` before fitting any model: train seeds
1000–1004, validation 2000–2004, test 3000–3004. Original baseline and reserved
100–104 seeds are not used. Distinct seeds and hashed geometry/initial-pose
identities are checked across partitions. Both policy episodes for one scene
belong to the same partition: random timestep splits would leak scene structure.

Collect each partition using the same config and two frozen controls. Export
structured raw-unit observations, proposed/executed commands, next observation,
terminated/truncated, energy/collision diagnostics and schema/scene/episode/step
metadata. These are transition records, not independent statistical replicates.
Only observations/actions are learner inputs; IDs, seed metadata, safety flags
and evaluation truth are not shortcut features. Sensor units differ from the
adapter's normalized vectors and must be deliberately encoded by a future model.

Preserve raw logs, views and per-run config/source/runtime manifests separately
from sanitized learner records. The root manifest hashes every generated file.
The verifier checks hashes, seed/scene disjointness, episode-to-scene mapping,
observation fields, consecutive transitions and terminal records. JSON parsing
rejects duplicate keys, nonfinite values and overflowing numeric literals.
Artifact paths cannot escape the dataset root.

Tests generate the full dataset twice with Python sockets denied and compare
all bytes. Negative cases cover overlaps, corrupted files, misplaced scene
identity, hidden observation truth and broken transition chains. Hashes detect
accidental corruption under a trusted root manifest; they do not authenticate
a maliciously replaced manifest. This is not a general untrusted-dataset schema
service. Large raw runs remain ignored; compact provenance is versioned.

## Consequences and limits

No neural framework, replay database, latent encoder or training loop is added.
The data make the next dynamics-model experiment possible, not already valid.
Test data are materialized for integrity checks, not used to fit/select a model;
no held-out performance result is claimed. All three partitions share the same
procedural generator, ideal sensors and fixed start position, so scene separation
does not establish out-of-distribution generalization.

The second PR was prepared against the first PR and retargeted to main after
the baseline was reviewed and merged. Issue completion follows integration;
software checks do not pass physical gates or resolve TRA-33's FMEA. After
baseline/data acceptance, TRA-53 can compare a small
predictive model to persistence/analytic controls on the frozen split, before
adding representations or goals.
