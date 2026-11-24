# TRA-53 — research baseline acceptance

2026-11-24. Reviewed implementation: `0484f0aa80ccfaed58d72bd77e70c865c8f9e4d3`,
[PR #3](https://github.com/carloscastrillo/d4x/pull/3). This decision accepts the
versioned research deliverable. PR integration remains a separate GitHub step;
no automatic merge is requested or enabled by this document.

| Existing Linear acceptance criterion | Evidence | Assessment |
|---|---|---|
| Versioned implementation, tests and operating evidence | Learned PCA2/PCA3, trained sensor dynamics, serialized models, 56 passing tests; CI at reviewed SHA | Met for the simulated research slice |
| Metrics, repeated experiments and baseline comparison | Sessions 03–05; persistence/no-action/current/duplicate controls; repeated byte-identical runs | Met, including negative outcomes |
| Risks and edge cases | ADRs 0003–0005; data identity repair; causal episode alignment; scene coverage/width and failed usefulness gates | Met with explicit limitations |
| Physical protections independent of learning | No hardware/actuation path added; deterministic simulator controls retained; inference only evaluated offline | Software boundary preserved; physical protections NOT validated |

The issue does not require a positive experimental outcome or useful planning
confidence. Requiring those as additional completion criteria would conflate
delivery of the baseline with acceptance of a planning/safety model. The current
predictors are accepted only as research controls: compressed PCA and one-step
history fail their comparisons, and all reported interval usefulness gates fail.
Neither memory nor planning is promoted on that evidence.

Current GitHub state checked: private repository; no submitted change requests
or open review threads; [CI success](https://github.com/carloscastrillo/d4x/actions/runs/45473025702).
Independent code reviews and full local checks are recorded in session results.
Original numeric artifacts remain preserved. Source/artifact hashes are checked
against this exact Git commit rather than concurrent downstream source files.

Decision: accept TRA-53's research scope and unblock its existing downstream
research tasks. Do not close any epic, physical gate, learned-goal competency or
planning readiness gate. Dependent code is developed on a branch stacked on
PR #3 while that PR awaits integration.
