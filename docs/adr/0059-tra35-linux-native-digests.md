# ADR 0059: Linux-native model pins for offline trace recovery

Status: proposed; frozen before full evaluation. TRA-35.

## Decision

Preserve ADR 0058's failed Windows digest gate and its recorded result. In a
private temporary archive of the same source and frozen Python 3.12.10
environment, regenerate all ten models with the original `reaching.train`,
protocol, goals and seeds, without executing evaluation scenes. Hash the exact
exported bytes. Record and freeze all ten Linux digests and their corresponding
historical Windows digests before any complete evaluation.

Only in that temporary archive, overlay the session-08 expected manifest's ten
model digest values with the frozen Linux values. Verify that exactly those ten
keys changed and all other manifest content is unchanged. Do not change runtime
code, inputs, model bytes, or the digest assertion. Trace the unchanged
`supervised_reaching.run(Path(target))` twice in separate fresh output paths,
regenerating all models and verifying each against the overlay. Use the same
namespace checks and separate positive control specified in ADR 0058. All
evaluation scenes are already spent. Stop if preparation, pinning, namespace,
control, digest guard, full run or trace fails.

Compare all twelve output hashes across the two Linux runs and with the original
Windows results, and compare per-arm metrics. Report exact differences and
never describe the failed original cross-platform digest gate as passed. Trace
coverage and deployment limitations from ADR 0058 remain in force.
