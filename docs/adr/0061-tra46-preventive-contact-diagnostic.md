# ADR 0061: Residual guarded-contact ray diagnostic (TRA-46)

Status: preregistered before diagnostic implementation or inspection of outcomes. Base: 284c890ea2dae592530a41c070fff13acf9854f4.

## Decision

Replay all 13 already-spent TRA-63 guarded contact episodes from the retained session 36 artifact, after verifying the recorded episodes and all five model hashes against its committed verification. Preserve the original controller, observations, supervisor, timing, 0.18 m three-ray guard and trajectories. Record actual pre-step observations, proposed and applied commands, state, first contact and total contacts, including interventions; require replay results to match the archived records exactly. Reconstruct nine nested ideal rays at the same state and compare their minimum to the same 0.18 m cutoff; do not feed those rays or true geometry to the policy.

For each contact select one guarded noncontact episode from the same scene and training seed whose intended constant wheel command has the smallest Euclidean distance, ties broken by goal index; selection uses no ray or contact trajectory outcomes beyond the archived contact label. Report the distance and evaluate the same pre-first-contact tick, or the last available tick if the control terminates earlier, with that limitation explicit. Multiple cases may share a control. Report cues on positive-translation proposals and separately for other commands; an extra ray is a distinct usable cue only where three rays exceed the cutoff, nine do not, and the original proposal translates forward. Three or more contact episodes meeting this fixed criterion constitute repeated diagnostic evidence, not proof of effectiveness; report the number of unique scenes and corresponding matched-control false cues.

Classify three-ray cue, nine-only cue and neither at the immediate pre-contact step, and describe reverse/turning commands separately. If feasible, record collision geometry as audit-only labels and do not infer a cause unsupported by geometry. Earlier cues may be reported descriptively, without changing the fixed primary screen. Do not change any policy, train on audit data, run new scene evaluations or infer physical safety. Any intervention experiment requires a fresh preregistered test.

## Evidence and limits

Implement only an isolated experiment module, retain original raw runs, and create two independently generated socket/DNS-denied output directories. Compare canonical hashes and report trace-level replay agreement, control selection, cue counts and limits. Run focused tests, Ruff and mypy. This is post-hoc diagnostic analysis on 13 dependent, previously observed ideal-simulator episodes, not an independent performance or safety estimate.
