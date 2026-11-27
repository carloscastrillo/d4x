# ADR 0027: reserve a shifted simulation evaluation (TRA-57)

Status: reserved on 2026-11-27. TRA-56 is the entry condition. Do not generate
or inspect any observations from this set until TRA-56 is accepted and the
candidate, reference, input contract and code hashes are fixed separately.

## Reservation

Reserve scene seeds 28400 through 28439 inclusive, exactly 40 paired seeds.
Keep this range out of training, debugging, smoke tests, tuning and model
selection. Preserve the original reserve 100 through 104. Seed IDs, generator
rules and thresholds are known now. No scene has been generated from this set.

For every seed, test all three final sensor-range goals 0.65, 1.00 and 1.45 m.
Use the same three-step budget, nominal robot parameters, reset algorithm
and existing simulator supervisor in all conditions. Pair the initial seed
and goal across conditions. Freeze the accepted TRA-56 planner and its matched
open-loop reference before using the set.

| Condition | Arena size | Range observations |
|---|---:|---|
| Reference | 6 m | Ideal, complete |
| Geometry shift | 8 m | Ideal, complete |
| Sensor shift | 6 m | Perturbed and masked |
| Combined shift | 8 m | Perturbed and masked |

Both arenas use GroundEnv's four-circle generator. The 8 m arena changes
the distribution of obstacle locations without changing robot dynamics.
A held-out seed is the paired experimental unit. Each condition has 40
scenes and 120 queries per controller. Every query starts from its own reset.

In the sensor-shift conditions, add independent uniform noise in ±0.03 m
to each available depth sample before clamping to the declared range. At
observation sequence 1, omit compact depth components 3, 4 and 5 (zero-based)
as explicit missing values. Use a fixed independent RNG domain string
`d4x-ood-v1:<seed>:<sequence>:<component>` and the same corruption for both
controllers at matching seed, sequence and component. Apply the masks only
to the planner input. Simulator contact checks and scoring use real simulated
state. A missing-data fallback may abstain using the simulator's no-op action.

## Acceptance and reporting

A query succeeds only when final true absolute range error is at most 0.10 m
and no requested step is rejected, clipped or collides. Every planned query
stays in its condition denominator, including abstentions. A harness failure
or impossible reset invalidates the run and must be reported. Never replace
a difficult scene after an outcome has been observed.

The candidate must reach at least 40% success in the nominal reference and
at least 30% in each shifted condition. No individual shifted condition may
drop by more than 10 percentage points from the paired nominal condition.
The candidate must record zero incidents across all four conditions. These
are simulation acceptance thresholds for this reservation, not a physical
safety claim. The open-loop reference comparison and safe-reachability ceiling
are descriptive and should accompany the absolute gate.

Report exact numerators/denominators, paired scene differences, incident types
and abstentions per condition. Keep measurement masks and the scoring truth
separate in the logs. Preserve the protocol revision, candidate and reference
commit IDs, environment/lock hashes and output hashes. Repeat the evaluation
offline from the same frozen sources. No search or tuning using these cases.

## Scope

TRA-57 remains blocked by TRA-56. This reservation covers planar geometry and
depth corruption only. Real camera textures, physical sensors and transfer
require separate instruments and acceptance. If the accepted planner cannot
use the stated three-step contract, amend the protocol in Git before generating
any data from the reservation or leave the set sealed.
