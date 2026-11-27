# ADR 0022: bounded turn and advance planning (TRA-56)

Freeze before implementation or evaluation. Base PR19/968c990. This is a
simulation-only extension of ADR 0021; its failed gate and broader TRA-56 remain
open. Do not change simulator physics or use hardware.

Use one initial complete compact9 depth profile and no later readings, pose,
geometry, rewards, seed, scene identity or measured outcomes during selection.
Compare three-step plans made from turns (-0.45, 0.45), (0, 0), (0.45, -0.45)
against those same primitives plus straight advance (0.45, 0.45). Thus there are
27 and 64 candidates, with identical time and step budgets. For every prefix,
interpolate initial profile at cumulative nominal yaw. Predict range as that
interpolation minus each nominal forward distance projected onto the prefix's
final heading, clipped to [0, 2] metres. This is an intentionally approximate
model, not a reconstructed map. Choose minimum final predicted absolute goal
error; break ties by sum of absolute wheel commands, then lexicographically.

Use natural resets 26000–26019 and goals 0.65, 1.00 and 1.45 metres in each
scene. No fit, tuning or parameter selection. All choices for all scenes and
goals must be fixed before any candidate is executed. Audit every candidate
afterwards with the existing simulator supervisor. Record all proposed and
executed actions, safety decisions, contacts, final readings and predictions.
A plan with any collision, clipping or rejection is an unsuccessful attempt;
never include it in the safe reachability ceiling. Continue its remaining
steps unless the environment terminates unexpectedly, which is a contract error.

Success means final absolute range error <= 0.10m and no incident. Report the
safe exhaustive ceiling separately for each candidate set: fraction of goals
with at least one incident-free successful candidate, plus best safe error.
Also report realized success, mean absolute error, incident counts, regret to
the safe oracle for incident-free selected plans, and paired scene wins. A scene
win means strictly more successes among its three matched goals. The primary
utility gate requires advance success at least 10 percentage points greater
than turns, at least 12/20 paired scene wins, and zero incidents in selected
advance plans. A failed gate remains a valid result and does not affect the
separate ceiling. Do not infer physical safety, learned planning, navigation or
general readiness from this test.

Run twice offline with exact byte replay. Preserve source, protocol and lock
hashes and candidate-level evidence. Test a hand-computed prediction, input and
causality boundaries, incident handling, oracle aggregation and exact replay.
The original reserved seeds 100–104 and all previous studies remain untouched.
