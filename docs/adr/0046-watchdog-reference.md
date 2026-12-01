# ADR 0046: Independent watchdog reference simulation

Status: proposed; frozen before implementation and results. TRA-34.

## Context and decision

The existing GroundEnv supervisor accepts an explicit emergency flag and clamps wheel actions; it has no independent heartbeat deadline. Specify a separate reference contract on a deterministic integer millisecond clock, not a hardware controller or integration. Output defaults to zero and remains latched after any fault until an explicit healthy rearm. Faults take precedence over rearm in the same tick. Rearm produces zero; motion requires a new command on a later tick, preventing reuse of a stale command.

A healthy heartbeat is an incrementing nonnegative integer counter. Repeated, missing, decreasing or invalid counters do not refresh it; at age >= 100 ms the watchdog latches. Emergency stop, invalid/nonfinite/out-of-range wheel command, or invalid/decreasing time latch immediately. Each healthy command comprises two finite values in [-1,1]. These 100 ms and integer tick assumptions are hypothetical, not hardware timing requirements. A fault at rearm cannot be overridden; recovery requires a fresh heartbeat, valid command, emergency released and explicit rearm. Independent timing means the harness advances watchdog ticks even when policy messages stop; it does not demonstrate process or electrical independence.

## Frozen checks and evidence

Run fixed scenarios: boot defaults stopped; healthy rearm and fresh command; emergency with same-tick rearm; malformed/nonfinite/out-of-range command; missing and frozen heartbeat at deadline; persistent latch and healthy explicit rearm with no stale command replay; clock regression. Assert zero output on all fault ticks, latch until healthy rearm, and zero on rearm. Two offline runs must produce identical canonical JSON and SHA-256, with scenario inputs and output traces preserved. The simulator is deterministic; no seeds or learned policies are involved.

## Alternatives and consequences

An in-process timeout alone cannot establish independent stop authority; it is only a reference for a future physically independent supervisor and cutoff. No hardware pins, purchase, flight, physical timing, fault coverage, certification or braking guarantee is implied. FMEA and hardware-specific independent verification remain mandatory before powered operation.
