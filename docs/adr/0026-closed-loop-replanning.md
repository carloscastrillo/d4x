# ADR 0026: closed-loop replanning (TRA-56)

Freeze before implementation and evaluation from 435a597. ADR 0024's longer
advance failed its gate, so both policies use only the original three-step
repertoire: turns (-0.45, 0.45), (0, 0), (0.45, -0.45), and advance
(0.45, 0.45). Physics, supervisor, geometry and goals are unchanged. This is
offline simulation only; no safety ownership changes.

Use natural resets 28300–28319, goals 0.65, 1.00, 1.45m, and three steps per
episode. Each policy receives the same initial compact9 profile for each scene,
goal and condition. Fixed selects once with ADR 0022's predictor and tie breaks;
replan selects at each tick using the current profile and remaining horizon,
padding candidate suffixes with no-ops to three steps for the same predictor.
It executes only the first action. Policy input is solely current profile,
goal and remaining horizon, never future observations, simulator truth or seed.

Evaluate ideal, noisy, and missing conditions. Noisy adds independent Gaussian
noise sigma 0.03m to each compact ray, clamped to [0, 2]. Missing uses the same
noise and independently masks each ray with probability 0.10. Generate each
noise/mask pair via `random.Random(f"{seed}:{tick}:{ray}:adr0026")`, drawing
gauss(0, 0.03) then random(), so both policies get the same perturbation for a
given seed/tick/ray even when their states diverge. Fixed only observes tick 0;
replan observes ticks 0, 1, 2. An incomplete profile triggers one no-op at that
tick; fixed commits three no-ops if its initial profile is incomplete. Record
profiles, chosen plans, actions, fallbacks, safety decisions and final measured
range. No policy uses audit truth in selection.

Success means incident-free final central range within 0.10m of goal; collision,
clipping or rejection is an incident and fails the attempt. Report successes,
mean absolute error, incidents, fallback ticks and paired scene wins for each
condition (a win is strictly more successes across the three goals). Primary
gate: in ideal condition replan gains >=6/60 successes and wins >=12/20 scenes,
with zero selected incidents across both policies and all conditions. Noise and
missing results are descriptive; report failure without retuning. Report both
policies' executed step counts and all anomalies; unexpected termination is an
error. Exact replay twice and retain per-episode evidence and hashes. Original
reserve 100–104 and previous evaluation blocks remain untouched. No claim of
physical safety, learning or navigation follows.
