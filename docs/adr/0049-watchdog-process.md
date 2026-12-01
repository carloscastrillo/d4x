# ADR 0049: Watchdog process separation experiment

Status: proposed; frozen before implementation and observation. TRA-34.

## Decision and protocol

Reuse ADR 0046's unchanged watchdog and hypothetical 100 ms timeout in an offline host simulation. A safety process owns its monotonic clock, watchdog and mock actuator; a separately spawned policy child sends messages, never ticks the watchdog. A parent harness observes events. No motors or hardware are accessed. Compare two independent runs by canonical semantic events only, excluding process IDs and times. Record elapsed expiry observation separately; it is descriptive, not a timing guarantee.

Use a healthy initial explicit rearm (zero output), then a later fresh heartbeat and nonzero command. Hold that last accepted command constant in the safety process when the policy stops producing messages; continue ticking with no heartbeat. Two cases: a policy blocked awaiting release, and a policy that exits early. Require timeout at watchdog age >=100 ms to latch and force the previously nonzero actuator to zero. A fresh heartbeat without explicit rearm must remain stopped; a subsequent fresh heartbeat plus explicit healthy rearm returns zero; a later fresh command permits motion. For the exited child, a newly spawned child supplies recovery messages. Observe the fault within 5 seconds after the last accepted heartbeat; this is an outer test allowance, not a safety deadline. Failure, child exception, or observation timeout fails the experiment, never counts as success. Bounded process cleanup is mandatory.

## Acceptance and limits

Both cases must produce all ordered outcomes above, with the stall process alive at expiry and exit process confirmed dead. Repeat twice; semantic artifacts must be byte-identical. Use Python multiprocessing spawn and local IPC, without network dependence. This demonstrates host process/clock separation for the tested executions only. Operating-system scheduling, IPC failure, host failure, physical stopping, safety certification, and deadline guarantees are not established. Hardware-specific independent cutoff and safety gates remain open.

## Alternatives

A deterministic single-process tick replay remains useful for model boundaries but cannot show that another process continues to evaluate time while policy stalls. A real-time guarantee or hardware experiment is outside this scope.
