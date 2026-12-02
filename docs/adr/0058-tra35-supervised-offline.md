# ADR 0058: Kernel trace of supervised reaching offline replay

Status: proposed; frozen before the measured replays. TRA-35.

## Decision and procedure

Audit the already integrated PR #55 pipeline at scientific source commit
`25f5d32e8941572ef6acce2e9cc224d236391360`. This is a repeat of spent
nominal scenes 65000–65019, eight pinned goals and training seeds 11, 22,
33, 44 and 55, not a new experiment or use of reserved seeds. Invoke
`d4x.supervised_reaching.run(Path(target))` directly in a fresh Python process:
this regenerates all ten progress/uniform models and evaluates untrained,
random, heuristic, progress and uniform arms, writing twelve create-only files.
It bypasses the module CLI's Python socket denial so it cannot hide attempts.

Prepare an archive of that commit, uv, CPython 3.12.10, frozen dependencies
and strace before isolation, in a private local temporary directory. Verify the
lock hash and exact installed versions. In an unshared user/network namespace,
require a distinct network namespace, only loopback DOWN, and empty IPv4 and
IPv6 route tables. Do not change host networking or radios. Separately trace a
local 127.0.0.1:9 connection attempt and require `ENETUNREACH` in the trace.
Trace each complete Python process tree using `strace -f -e trace=network`,
excluding preparation and control. Run twice into distinct absent paths.
Compare every SHA-256 with the other run and the published session-35 hashes;
the pipeline itself checks every regenerated model against session 08. Record
any platform differences and actual report metrics, not just pass/fail.

Stop and report partial evidence if preparation, namespace checks, positive
control, complete execution, model checks, or trace capture fail. Never label a
smoke test a complete replay. Publish this decision before measured runs; keep
raw traces and synthetic outputs private and retain compact versioned evidence.

## Alternatives and consequences

Python socket hooks and package-manager offline flags alone cannot observe
native system calls. A blocked namespace plus kernel trace gives bounded evidence
for the executed process tree only; it is not external packet capture, inspection
of other OS processes or proof of physical radio state. TRA-35 deployment
acceptance remains open until the target system and radios are inspected.
