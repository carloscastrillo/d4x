# ADR 0062: Guarded observation loss

Status: proposed; preregistered before implementation and development checks. TRA-34.

## Decision and fixed protocol

Extend the existing three-ray preventive guard with a pure explicit logical-time check, leaving its two-argument API, 0.18 m threshold, supervised evaluator defaults and 100 ms watchdog unchanged. A trusted caller supplies current logical time independently of the observation timestamp. A sample is usable only with three finite nonnegative numeric ranges and finite nonnegative timestamps, with age in [0, 0.1] seconds. Missing, malformed, future and nonfinite samples fail closed for positive center velocity using the existing guard's advance cancellation; zero, reverse and in-place commands remain unchanged. No producer liveness, sample generation, freshness latching, authentication or hardware interface is inferred.

Before any fresh nominal scenes, exercise deterministic known development data through guard -> Route -> GroundEnv: valid and threshold boundaries, missing/stale/invalid/future samples, physical displacement and pose, explicit zero, and separate emitter loss at the 99/100 ms watchdog boundary. A recovered sensor sample alone must not rearm the latched supervisor; trusted rearm returns zero and only a fresh command can resume movement. Record failures honestly and do not run the prior or new nominal evaluation seeds. Run focused tests, Ruff and configured mypy. Preserve this registration as its own commit before implementation.

## Alternatives and consequences

Silently treating missing readings as clear permits blind advance; changing the watchdog or adding a sensor interface broadens this simulation contract without evidence. This does not establish physical braking, full collision avoidance, timing guarantees or sensor authenticity. The 100 ms sample age is a logical simulation bound, not a measured hardware limit; reverse and rotation remain permitted.
