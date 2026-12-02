# ADR 0064: Range dropout robustness

Status: proposed; preregistered before implementation, development checks and nominal outcomes. TRA-34.

## Fixed protocol

Compare three paired arms: clean guard observations, absent samples, and held last truly captured samples. The same live emitter sends every 50 ms; only guard input is affected in ticks [6,12) and [20,26). Capture and current times use tick / 20 seconds, independent of the simulator's accumulated float time; held packets keep the prewindow timestamp. The existing guard_observation and its inclusive float timestamp + 0.1 rule remain unchanged. The policy, goal and hold evaluator continue receiving normal simulator observations; this is not end-to-end sensor loss.

Regenerate the five historical progress models from unchanged TRAIN and verify each against session-08 SHA-256; use the eight pinned goals and common scenes 65500–65519, five training seeds, for 800 paired episodes per arm. These scene IDs were checked against existing source and protocol text and are disjoint from reserved 100–104 and 28400–28439. Reuse supervised reaching: maximum 40 movement ticks, then four zero hold ticks, with initial-achieved exclusions and stable contact-free success unchanged. No tuning on this block.

Capture applied actions and collisions after the supervisor and environment. Report exposure (window, missing, held-valid, held-stale), interventions, invalid-sample positive applied center motion, watchdog and goal-hold violations, contact episodes by actual center forward/reverse/zero, per-seed totals and matched contact/success transitions. Each fault arm passes only if invalid positive motion, watchdog and hold violations are zero, stable success rate loss versus clean is at most 5 percentage points, and contact episodes do not exceed clean. Report raw counts and denominators, including episodes ending before a fault window. Preserve any failure.

Publish this registration before development. Deterministic known-scene tests must check fault-window edges, held timestamp and inclusive expiry, genuine Route -> GroundEnv application, goal zero, and unchanged default evaluation. Freeze and publish source and tests before two independent create-only replays, with Python socket creation/connect/DNS denied, comparing SHA-256 for all output files. Record commands, model hashes, results and limits. No hardware, learning, new noise model or changed watchdog is introduced.

## Alternatives and limitations

A whole-system perception failure would change the policy and goal evaluator, which this bounded guard integration does not test. These fixed fault windows and ideal simulated rays cannot establish physical safety, real-time guarantees or fault prevalence. Reverse and rotation remain permitted and contacts are classified from applied center motion.

## Preregistered development amendment

Before nominal outcomes, a known action (0.9, 0.3) showed the invalid-sample guard's independent wheel subtractions could leave a positive 5.55e-17 wheel sum. The invalid-only path will instead compute one half-differential and return (turn, -turn), making cancellation exact while retaining the existing near-surface guard for valid samples and leaving reverse/rotation unchanged. This corrects the strict zero-positive gate, without changing its threshold or the age bound. A development regression is required before source publication.
