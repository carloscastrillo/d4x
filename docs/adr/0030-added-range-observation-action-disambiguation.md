# ADR 0030: one added range sample for action disambiguation (TRA-46)

Status: frozen before implementation or outcome generation, 2026-11-27.
Base: 83d14e60baef4b0ab4e034870e9eca7c03598322. This is a simulation-only
follow-up to ADR 0020. It asks whether one physically interpretable range
sample resolves a compact9 observation alias whose worlds require different
actions under a fixed one-step objective.

## Fixed paired intervention

Use exactly 20 controlled pairs, layout IDs/seeds 28600--28619. These IDs are
exclusive to this experiment and do not denote a sample from natural scenes.
For each ID, set the body to the arena center, heading zero, and reset with that
ID for lifecycle initialization. Set the single obstacle center distance to
`0.90 + 0.003 * (seed - 28600)` m and radius to 0.05 m. The paired worlds place
it at body-relative angle +5.625 degrees or -5.625 degrees. No other obstacles
are present. The offset is the first omitted positive ray of the 17-ray stripe;
the nine compact rays are at multiples of 11.25 degrees. The obstacle's angular
half-width is below 3.2 degrees throughout this distance range, so it misses
all compact rays. The worlds therefore have exactly matched compact9 inputs.

The sole added observation is one ideal range sample at body-relative +5.625
degrees, captured at the same state. Both candidate actions use magnitude
`c = (pi/32) / (2 * 0.6 * 0.1 / 0.25)` (about 0.204534), so nominal yaw is
exactly 5.625 degrees. The fixed augmented policy requests
(+c,-c) when this reading is below 1.5 m, otherwise requests (-c,+c). The
compact-only baseline always requests (-c,+c). Commands and rule are fixed
before measuring outcomes. The
objective is maximizing the actual central range after one accepted pure-turn
step. The oracle action is the better of those same two candidate actions as
scored by actual next central range; a tie is not a distinct-action pair.
Geometry is used only by the simulator and outcome audit, never by either
policy. No model is fitted and no outcome is used to select a rule.

## Measures and gates

Record both Frames, compact9 values, added sample, fixed policy action, both
candidate outcomes, oracle action, score margin, and safety/contact status.
Require exact paired compact9 equality; added samples on opposite sides of the
1.5 m threshold; distinct unique oracle actions; both candidate turns accepted,
unclipped and contact-free; and an oracle margin of at least 0.25 m per world.
Report exact correct/total action counts and mean central-range regret per
world and per pair. The frozen success gate is all 20 pairs passing the
structural checks, augmented policy accuracy 40/40 worlds, compact-only
accuracy 20/40 worlds, and paired accuracy gain 20/40 worlds. Failure is
reported without changing the fixtures or rule. The controlled balanced construction implies no estimate
of how often this alias occurs in naturally generated scenes.

Repeat the full deterministic replay twice with Python socket, connection and
DNS hooks denied. Require byte-identical evidence and matching protocol,
source, lock and artifact hashes. Add a small test of the geometry/ray
construction and independent action/regret scoring. Do not add dependencies,
change simulator physics, policy, reward, sensor contract, or hardware. These
results cannot establish physical calibration, safety or general policy value.
