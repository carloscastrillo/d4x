# Session 17: bounded local formats (TRA-88)

Protocol [f33e5e7](https://github.com/carloscastrillo/d4x/commit/f33e5e7f135bab8e93abd8eca3f46fc23fc6e204)
was committed and pushed before implementation and outcomes. This is functional
storage evidence; no new natural-scene evaluation, model-benefit or physical gate.

## Observed results

- 23 initial storage cases passed in1.84s. Final owner checks passed55 tests in
  1.57s across storage, memory and observations; one existing full memory study
  was excluded locally because its unchanged parent passed181 CI tests.
- Ruff lint/format97 files and strict mypy43 source files pass. The documented
  Python example executed after blocking socket/connections/DNS before imports,
  recovering exact sensor packets, recurrent state and contextual recall.
- Two migrations of one real 3-step IMU engineering episode (seed11, scene20000,
  random policy) produced the same bytes in all three files. The legacy source
  remained unchanged and its SHA256 is recorded. The small 2-input memory fixture
  independently verifies exact continuation; it is not a learned sensor model.

| Artifact | Bytes |
|---|---:|
| frames.jsonl (3 Frames) | 3,338 |
| memory.json (2 FIFO records) | 716 |
| manifest.json (completion marker) | 339 |
| Total bundle | 4,393 |
| Preserved legacy source | 5,270 |

These sizes describe this small fixture, not typical/default model costs.
[Verification and runtime/source hashes](verification.json) and the
[exact example manifest](manifest.json) pin evidence. Raw paired directories are
`experiments/runs/session-17-storage-final-checks/test_real_imu_migration_replay0/`.

Tests protect a literal Frame wire fixture (including missing value and older
capture), create-only destinations, exactly1MiB/256-frame boundaries, bounded
iterator consumption, source projection, cursor/order/episode consistency,
versions, byte/record quotas, corrupt/checksummed invalid data and unsealed or
truncated chunks. Independent review reproduced an early consumption defect:
the first oversized Frame still caused later input to be read. Incremental
validation now stops at that first Frame; the regression asserts consumption1.
Declared checkpoint byte quota above1MiB is rejected before directory creation.

All four cleanup angles and independent static correctness review are complete.
The existing Frame/Memory code, physics and learners remain unchanged. A repeated
checkpoint read is retained to reuse its owner's validation.

## Reproduce

```powershell
uv run --offline --frozen pytest tests/test_storage.py
```

The [API example](../../docs/storage.md) exercises the public writer/reader.
Global tests deny Python network; this does not certify native/OS traffic.
The importer deliberately drops action/audit fields and is not a training-data
replacement. SHA256 is not authentication. An incomplete write remains unsealed
and is rejected; OS durability, power cuts, energy/RAM use, encryption, retention
and safe boot selection/recovery remain outside this result (TRA-90/deployment).
Full regression CI is recorded in the published PR after its actual result.
