# ADR 0051: Separate simulated operator rearm

Status: proposed; frozen before implementation and observation. TRA-34.

## Decision and protocol

Model a trusted operator control channel separately from policy command delivery in a deterministic logical-clock host simulation. The independent simulated supervisor owns the existing watchdog and the mock output; policy messages cannot request rearm. This is a contract simulation, not an actual process, security boundary, or physical controller. No hardware or network is used.

Start latched with zero output. A trusted operator rearm requires a fresh healthy heartbeat, returns zero and establishes a new command generation. Only a policy command created strictly after that rearm, in the current session and generation, with a strictly increasing sequence and valid provenance can move the mock output. The supervisor validates creation and arrival logical times, rejects future, delayed or expired commands (maximum age 10 ms inclusive), duplicates, prior generation/session, and wrong-channel messages; rejected commands never become output or refresh the watchdog. A fault clears any held command and invalidates the generation. The watchdog timeout remains the hypothetical 100 ms. Fault precedence and time regression yield zero. Restart starts latched in a distinct session; previous session messages and rearm tokens cannot authorize motion.

Use a deterministic ordered replay covering initial stop, operator-only rearm, a later fresh command, a held nonzero command and expiry, policy rearm forgery, queued pre-fault and pre-rearm commands delivered after rearm, duplicate and stale commands, wrong provenance, wrong generation, old session after restart, repeated operator token, and fresh post-rearm recovery. Include boundary tests for age 10/11 ms, watchdog 99/100 ms and time regression. No rejected message may apply a new command or extend heartbeat; a harmless duplicate preserves the currently held output only until watchdog timeout. Require all prescribed outcomes; otherwise the gate fails. Run two independently generated canonical traces offline with Python socket/DNS denied, compare bytes and record SHA-256. Focused tests must exercise the contract and negative controls. Publish the exact commands and results.

## Alternatives and limits

The existing session-33 host process experiment demonstrates a separate supervisor process but takes rearm from the policy queue and holds a constant command. This work addresses message semantics in a deterministic model, not process isolation. Actual IPC authentication, queue transport, crash persistence, concurrency, clock trust, operating-system scheduling, deadline guarantees, and physical cutoff remain unvalidated. Real deployment requires an independently designed trusted operator channel and hardware safety gates.
