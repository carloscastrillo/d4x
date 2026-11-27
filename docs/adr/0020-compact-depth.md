# ADR 0020: compact planar depth observations (TRA-46)

Status: frozen before implementing or collecting outcomes. Base PR17/2239fd1.
TRA-44 is Done. This simulated sensor is the first slice of TRA-46. RGB,
measured energy and camera-domain changes still require separate evidence.

## Measurement and encoder

Reuse the existing simulator ray intersection for a body-relative depth stripe
of 17 equally spaced angles from -pi/4 to +pi/4. Return 9 dimensionless features
by keeping even-indexed samples, dividing by the configured maximum range, and
preserving explicit nulls at selected missing samples. This fixed angular
encoding gives comparable values within its declared calibration. No imagery,
pose, geometry or episode identifiers are encoder/predictor features. Add a
versioned Frame v1 channel with capture time, frame and normalization reference.
Keep the existing 3-range observations, physics and prior datasets unchanged.
A learned RGB encoder or wider raster is deferred until this information test.

## Verification fixed before outcomes

First replay ADR0017's five existing world pairs from their pre-step state; use
fixture geometry exclusively inside the simulator. The raw scan occurs before
the same accepted action. Compare recorded legacy input equality and encoded
separation. Require at least 4/5 pairs with a maximum per-feature difference of
at least 0.125 (0.25m at the 2m range cap). Report actual next-central target gaps.

Then evaluate scenes 24000 through 24019, generated from normal reset, with
one independent reset for each of the six turn commands c = -0.85, -0.65,
-0.45, +0.45, +0.65, +0.85. Request (-c,c). Measure actual next central reading.
Use the same linear interpolation at the requested yaw from nominal simulator
kinematics for the legacy 3 rays, compact 9 rays, and raw 17 rays. Baselines share
action and observation time; none receives true next heading or reading. Reject
clipped commands, contact or a nonzero translation. No model fitting or
adjustment against these scenes. Each scene contributes equally. Report MSE in
m² and paired scene wins; all six turns within a scene are repeated probes, not
independent scenes. Gate: compact improves mean MSE at least 20% and wins at
least 12/20 scenes versus legacy 3. Raw 17 is a resolution reference, not a gate.

Record every prediction and input profile. Compare complete deterministic
artifacts across two offline runs. Check a known geometry, selected null masks,
Frame wire transport, invalid dimensions/values, unchanged 3-ray values and
create-only output. Separately measure capture+encoding wall time on the current
host, 7 batches of 1,000 after 100 warmups, reporting median batch time per call
and maximum batch value. Record the workload and host. Stored feature count is
a size proxy. No physical or simulated camera energy value is available; actual
camera latency, power, lighting, domain robustness and useful learning stay open.
Never feed experimental observations to motor safety. No hardware interaction.
