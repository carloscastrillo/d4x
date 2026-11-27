# ADR 0024: multi-length advance (TRA-56)

Freeze before implementation or evaluation, from PR20/d443790. This offline
simulation experiment changes only the action repertoire from ADR 0022; it
does not change physics, geometry, safety ownership, goal definition or budgets.
The broader TRA-56 remains open.

Compare the existing three-step repertoire of three turns/no-op plus straight
advance (0.45, 0.45), 64 candidates, against the same repertoire with one
additional straight action (0.90, 0.90), 125 candidates. Both use the same
initial compact9 profile, three steps, nominal-motion prediction and causal
selection and tie breaks from ADR 0022. Predict each forward displacement using
its actual wheel magnitude. All scene/goal selections are fixed before audit.

Use paired natural resets 28000–28019, each with goals 0.65, 1.00 and 1.45m.
These scenes are previously unused; original reserve 100–104 remains untouched.
No fitting, tuning, or changing these choices after observing outcomes. Audit all
125 plans per scene with the existing simulator supervisor. A collision, clipping
or rejection makes a plan unsuccessful and excludes it from the safe oracle;
continue after rejection only if the simulator permits it. Preserve action,
safety, collision and measured range evidence for every candidate.

Success is an incident-free final absolute error <= 0.10m. Report safe exhaustive
reachability (fraction of 60 queries with at least one successful safe plan),
mean best safe error, actual selected success and mean error, incident counts,
mean safe regret, and paired scene wins (strictly more successes across the
three goals). The primary gate requires the augmented repertoire to gain at least
6/60 successes, win at least 12/20 scenes and incur zero selected incidents.
Report failure honestly and separately from the audit-only reachability ceiling.

Run exactly twice offline, compare all output bytes and retain compact report,
manifest and candidate-level replay evidence. Record source, protocol and lock
hashes and test prediction, causal choice, incident handling and aggregation.
This is not evidence of physical safety, learned planning or navigation.
