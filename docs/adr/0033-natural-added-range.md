# ADR 0033: natural-scene added-range utility (TRA-46)

Status: frozen before implementation and outcome generation, 2026-11-28.
Base: 3e0a47664cb4aeb35f61c3cfba634537f991a5a7. Simulation only.

## Protocol

Use 240 independent normal GroundEnv reset seeds 29000--29239, one paired start per scene. Profiles are ideal range measurements at vision.ANGLES[::2] (compact9), those nine angles plus +pi/32 (compact10), and vision.ANGLES (full17). Count measurements as 9, 10 and 17 respectively. Do not fit or tune any rule. At each profile, linearly interpolate at yaw +/-pi/32 and select the larger predicted central range; if the difference is at most 0.05 m select positive yaw. Freeze all three selections for all scenes before any action outcomes are audited. Replay each of the two pure turns from the identical reset state through the supervisor. Let c=(pi/32)/(2*wheel_speed*dt/wheel_base); commands (-c,c) and (c,-c) request positive and negative yaw respectively.

Record profiles, selections, both candidate outcomes, accepted/clipped safety, contact, actual central range, and selected incidents. For each profile report realized mean central range, paired gain against compact9 and wins/losses/ties with 0.05 m tolerance, plus oracle regret and correct actions outside that tolerance. Oracle compares the two outcomes; incident status is reported independently. The primary gate requires compact10 mean gain >=0.01 m, at least 10 decisive comparisons, wins >= twice losses and no more selected incidents than compact9. Full17 is a reference.

## Prespecified alias diagnostic

Before outcomes, preassign 120 consecutive pairs (29000+2k, 29001+2k), k=0..119. Eligible means maximum absolute difference across the nine inputs <=0.05 m. After choices are frozen, report eligible count out of 120, eligible pairs whose worlds have distinct oracle-preferred actions with both candidates nonincident and outcome margins >0.05 m, and how many of those separate by >0.05 m on the added ray. Report denominators and interpret only conditional on this fixed pairing; no outcome-driven selection.

Repeat two full deterministic replays with sockets, connection and DNS denied and compare byte-identical outputs, including source, protocol, lock and artifact hashes. Keep compact audit evidence under session-25, add a focused behavioral test and run static checks. No dependencies, physical qualification, sensor noise, policy training, hardware safety claim, or use of reserve seeds 28400--28439 and 100--104.
