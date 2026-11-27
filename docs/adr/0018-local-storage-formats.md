# ADR 0018: bounded local memory and telemetry (TRA-88)

Status: proposed; freeze before implementation and verification outcomes.
Depends on functional TRA-54, now Done; stacked on PR14. This is a storage
contract, not a new learned observation, privacy certification or boot manager.

## Decision and alternatives

Reuse Memory checkpoint JSON v1 and Frame JSON v1 without modifying either.
Use an immutable directory with `frames.jsonl`, `memory.json`, and `manifest.json`.
Write the manifest last as the completion marker. All files are create-only;
never overwrite an earlier run. SQLite, pickle, a service and a generic migration
framework add no needed capability to this first slice.

The telemetry bundle schema is v1, independently versioned from its nested
formats. Each chunk contains 1--256 Frames from one episode, contiguous sequence
numbers and nondecreasing assembly time. The first sequence may be any valid
nonnegative integer; the final episode/sequence must match the memory cursor.
Capture times, masks, units and calibration remain owned by Frame v1. This is
measurement telemetry, not an action/audit log or a replayable simulator state.

Fixed v1 limits: 1MiB telemetry, 1MiB checkpoint, 256 episodic records, 4KiB
manifest. Bound reads before JSON decoding and stop consuming overflowing input.
The manifest records schema, counts, exact byte sizes and SHA256 of both files.
These checks detect accidental corruption; they are not signatures/encryption.
A reader rejects an absent completion marker, corruption, unknown versions,
invalid nested data, ordering/cursor mismatch or any exceeded quota.

## Migration policy

There is no historical telemetry bundle v0 to invent. Provide one explicit,
lossy importer for existing IMU JSONL: extract only each row's `packet` Frame v1,
retain it exactly, discard action/policy/scene/audit fields, preserve the source
file, and record its SHA256. Cap this legacy input at 4MiB before parsing. This
is an archival projection; never feed it silently to an existing learner.
Checkpoint v1 remains unchanged. Reject other versions; any future migration
must get a new explicit source/target contract and fixture before deployment.

## Verification protocol (fixed before outcomes)

- Independent literal Frame wire fixture protects compatibility, including a
  missing value and an older capture; compare exact expected JSON, not only
  writer/reader self-comparison.
- Generate one existing simulated episode in the already-used engineering scene
  20000 with 3 steps, no new model fit/holdout. Export through legacy migration
  and reload the checkpoint. Compare every original packet and exact recurrent
  continuation/recall. Run twice and compare all three artifact bytes.
- Test existing destination protection, boundary byte/record limits, duplicate
  and regressing sequence/time, cross-episode and checkpoint mismatch, unknown
  versions, checksum corruption, invalid JSON, and missing/truncated files.
  Recompute hashes for a structurally invalid record to reach semantic guards.
- Check source preservation and source digest, and absence of audit/pose/action
  data from projected telemetry. Existing global fixture denies Python network.
- Report actual files/bytes, focused tests, Ruff/mypy and remote full CI. Preserve
  raw output locally and compact evidence with source/protocol/runtime hashes.

No timing or energy improvement threshold: this is a functional contract.
Report serialized bytes as a storage proxy, not joules or RAM measurements.
Flush/fsync, power-cut atomicity, OS isolation, encryption, retention automation
and boot selection/recovery belong to later deployment/TRA-90 acceptance.
An interrupted writer may leave an unsealed directory; readers must reject it,
never erase or silently repair it. Safety outputs are outside this format.
