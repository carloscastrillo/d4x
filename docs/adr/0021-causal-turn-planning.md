# ADR 0021: choose in-place turns from one initial depth profile (TRA-56)

Freeze before implementation or evaluation. Base PR18/3e6a42e. TRA-53 is Done.
This slice tests causal imagined selection on a deliberately restricted action
space. The prior recursive readiness result and broader TRA-56 remain open.

Use a single observation from the simulator reset. Enumerate exactly 27 plans
of three turn magnitudes from {-0.45, 0, +0.45}, commanding (-c,c). Keep pose
translation zero. Map cumulative nominal yaw to the initial angular profile
by linear interpolation. Every intermediate angle must lie in the measured
[-pi/4, pi/4] stripe. No later true readings, pose, geometry, reward, seed or
scene identity can enter plan selection. Estimate final central reading only;
the intermediate predictions exist for replay and credibility checks.

Choose the plan minimizing absolute error to the requested final range goal.
Break ties by sum of absolute commands, then lexicographically. Compare the
same planner with legacy3, compact9 and raw17 input, plus a no-motion control
(three zero commands). All variants get the same three-step budget. The
simulator measures observed final absolute error and contact/clipping. Evaluate
all 27 plans separately to establish the best reachable error for each goal;
this exhaustive oracle is audit only, constructed after all choices are fixed.

Natural resets use seeds 25000–25019, goals 0.65, 1.00 and 1.45m in every scene.
No fit or parameter selection. One seed is one paired scene, with three goal
queries and shared starting state. Report mean absolute target error, paired
scene wins, absolute regret vs exhaustive oracle, and area of applicability.
Primary gate: compact9 reduces mean target error by at least 20% and strictly
wins at least 12/20 scenes versus legacy3. Always report a failure. Secondary
comparisons to no-motion/raw17 are descriptive. Every plan must execute its
requested commands without contact, clipping or translation.

Run twice offline and preserve plans, predictions, target errors, oracle
outcomes and source/protocol hashes. Test a hand-computed plan, FOV/shape input,
no-observation signature, reproducible bytes and independent aggregation.
No new hardware, no pose or movement policies outside this discrete simulation,
and no behavioral claim beyond pure turns at standard reset. The original
reserve100–104 and all previous studies remain untouched.
