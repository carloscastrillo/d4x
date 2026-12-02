# ADR 0063: Durable supervised offline replay command

Status: proposed; frozen before replay outcomes. TRA-35.

## Decision

Implement a small repeatable command for ADR 0059 using the immutable archived
source `25f5d32e8941572ef6acce2e9cc224d236391360` and the ten previously
documented Linux model digests. Preserve the Windows manifest and alter exactly
those ten expected values only in a private temporary archive; validate the
overlay and retain the original digest guard. Do not round numbers or adjust
source, seeds or goals. The original cross-platform digest failure remains.

Provision Python 3.12.10 and locked dependencies before isolation. In a user
and network namespace require only loopback DOWN and no IPv4 or IPv6 routes;
separately trace a local connection control and require `ENETUNREACH`. Run the
entire original `run(Path(target))` twice under `strace -f -e trace=network`,
without CLI Python socket hooks, over the already-spent nominal scenes. Require
fresh output directories and retain both outputs, hashes, control and raw traces
in a user-chosen ignored Windows directory before WSL exits. Report exact
results and limits, avoiding host identifiers in committed evidence.

Stop on failed preparation, overlay validation, isolation, positive control,
execution, digest verification or trace collection. This is bounded evidence of
the exercised process tree, not target OS traffic or physical radio inspection;
TRA-35 deployment acceptance remains open.
