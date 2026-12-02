# Privacy and disconnected operation — policy v1

## Supervised pipeline trace attempt — 2026-12-02

The [TRA-35 preregistration](adr/0058-tra35-supervised-offline.md) was
published as `ac033a47e8801176c46037467735e89c594a0bc6` before execution.
Using the archived source `25f5d32e8941572ef6acce2e9cc224d236391360`,
CPython 3.12.10 and frozen dependencies, two attempts stopped at the first
regenerated model's existing hash check; no evaluation scenes ran. The isolated
namespace had only loopback DOWN and no IPv4 or IPv6 routes. A separate local
control produced a traced `connect` failure `ENETUNREACH`. Each partial process
tree trace contained zero network syscalls and 16 exit records. This is not a
complete pipeline audit.

Both Linux attempts produced `model-progress-11.json` SHA-256
`21a8c6e9936b1b7c883a48f1d623c8e93f594ee1804b50e2ab5400e74b528503`;
the verified historical model is
`79a7455def789bc3fa6ceeadcab30e8a0f363515cb33c516bbf306ec0a415c50`.
Both have 800 examples and identical field structure. Of 1,600 parameter
values, 23 differ, maximum absolute difference 2.220446049250313e-16; of
4,800 range values, 71 differ, maximum 1.887379141862766e-15. The difference
is numerical, not solely serialization; its precise cause was not established.
The original stop gate was not relaxed. At this stage full two-run evidence,
target OS traffic and physical radio inspection remained outstanding.

## Linux-native supervised replay — 2026-12-02

[ADR 0059](adr/0059-tra35-linux-native-digests.md) was published as
`50ec0cd8462f4e00a589359a511691f738f28967` before full evaluations. A separate
recovery generated ten Linux model digests without evaluation and fixed them
before either full replay. In the temporary archived source only, the expected
manifest was overlaid with those ten values; a structural comparison confirmed
that exactly those ten digest entries changed and nothing else. The unchanged
`run(Path(target))` regenerated and checked all ten models in each run, then
evaluated all five arms over the already-spent scenes and wrote twelve files.
No production code, tracked inputs or historical evidence were changed.

The environment used the frozen lock SHA-256
`3faf7ad1a69fec4908e33c5c28672dbd0461cb2a45540b833181738e8e640d38`,
CPython 3.12.10, Gymnasium 1.4.0, NumPy 2.5.5 and strace 6.19. The namespace
had only loopback DOWN and no IPv4 or IPv6 routes; the separate local control
observed `connect` returning `ENETUNREACH`. Two fresh runs took 24.31 and
23.11 seconds. Each complete Python process-tree trace had zero network syscall
records and 16 exit records. The twelve files were byte-identical across Linux
runs, but all twelve differed from the historical Windows hashes in
[session 35 verification](../experiments/session-35-supervised-reaching/verification.json).
The original Windows-digest gate therefore remains failed. The per-arm and
per-seed summaries, mean rates, five wins and reference gate result were equal
to the historical report; the report's model hashes differed. The rates were
untrained 89/775, random 94/775, heuristic 20/775, progress 235/775 and uniform
241/775; each arm excluded 25 initially achieved cases.

For reproduction, follow the private WSL preparation and namespace checks in
the kernel trace section below, substituting source `25f5d32` and keeping the
original manifest outside the measured process. Before either replay, call
`load_protocol` on `experiments/reaching.toml` and the session-06 goals; for
each original seed and each of `progress` and `uniform`, call
`train(protocol, goals, seed, name, io.StringIO())`, then write
`memory.export()` with `d4x.experiment.write_json`. Hash these ten files and
overlay only their `artifacts_sha256` values in a temporary copy of the
session-08 manifest. Compare the original and overlaid JSON structures after
restoring those values, and require equality and exactly ten changed keys.
Run the measured subprocess from the archived source under `strace -f -e
trace=network` using `python -c 'from pathlib import Path; import sys; from
d4x.supervised_reaching import run; run(Path(sys.argv[1]))' NEW_PATH` twice.
Do not invoke the module CLI, which patches Python sockets. Count trace lines
other than `+++ exited with ... +++` as network records; inspect any such line
and compare every output hash against the table and historical verification.

Linux SHA-256 values, also the independently frozen model pins:

| Artifact | SHA-256 |
|---|---|
| episodes.json | `e9f7a98e8b91cf9ec2c55da818720408435ef4460bdd51e1b9fa4e1e445c9003` |
| model-progress-11.json | `21a8c6e9936b1b7c883a48f1d623c8e93f594ee1804b50e2ab5400e74b528503` |
| model-progress-22.json | `d4a0cfec0f920557eb743be2cca654f610247e61240f24e98e0cde6b1f905b24` |
| model-progress-33.json | `8f3d03af03a1c3a5ad9d9c76b15705ff1ee2b39e028ede517c598201860d88d8` |
| model-progress-44.json | `e790ca7bc54e74ae4e2ca397f1a9c66640e04beb7c4f984775a6716fda93f4f7` |
| model-progress-55.json | `23fc27bd019b854ba1ca5cbe22d38aed7ee97b3dc20f1d256f10d65c58466484` |
| model-uniform-11.json | `8872fa0c6bcfa82ca4ebc72f8eead90e97e255abf30b8f2decccbc4cd2bc0ede` |
| model-uniform-22.json | `4637076df02b9475ff0a59ba1c554e58341c5e885fe1f9fb5c2f859523157108` |
| model-uniform-33.json | `6a57ee93a24f0a0d5919710cbe3fb3e59c434640e5ef69d3f9860c590c1b755a` |
| model-uniform-44.json | `6432f072e7abc5e89329a2c7fe5706eceb11c04f7f5d4a4924ea954edb4e186a` |
| model-uniform-55.json | `6323eed4cf1ec96002b25a5bb01cd50cc7e90816684007064f6e6fe903d12e70` |
| report.json | `c8719085187fc01fce2c441f879fae07c0f69b8667d0a98322312eb3ec73e825` |

This observes only the exercised Linux process trees, not other OS processes,
external packet traffic or physical radios. The temporary raw traces and outputs
were lost when WSL stopped; the compact evidence above is retained. Target OS
traffic, storage controls and physical radio inspection remain outstanding.
TRA-35 remains open.

## Durable repeat command — 2026-12-03

[ADR 0063](adr/0063-tra35-replay-command.md) was published as
`940762b86f91ee082a9c77cd07c50f7457f94167` before this repeat. In Ubuntu
WSL, prepare the same locked 3.12.10 environment and strace as described below;
then run this command while those tools are available. The destination must
not exist and should be a local ignored Windows directory that can retain the
synthetic outputs and raw traces:

```bash
bash experiments/tra35-offline-replay.sh "$PYTHON" "$STRACE" "$NEW_OUTPUT_DIR"
```

The command archives exact scientific commit `25f5d32`, checks the lock and
15 installed versions, and modifies only the ten documented Linux expected
digests in its temporary archive. The default Windows manifest and original
guard are intact. It verifies isolation and the separate failed local connect,
then traces two full direct `run()` calls. It compares all 12 output hashes and
rejects any non-exit trace record. Preparation may use network; the command
itself does not download packages. A failed run leaves its destination intact
for inspection; choose another absent destination for a repeat.

Both runs completed with all 12 hashes matching each other and the Linux table
above; each trace contains 16 successful exits and zero network syscall records.
The positive control recorded `ENETUNREACH`. The earlier Windows hash failure
remains; these repeats do not establish radio state, other OS activity or target
deployment isolation. Raw traces, two hash manifests and all outputs were
retained locally under ignored `experiments/runs/tra35-durable-20261203-3`.
The first setup attempt stopped before measurement because resolving a Python
symlink escaped the virtual environment; the command now preserves that path.

TRA-35 / E00-05. Technical policy and source audit, 2026-11-26.
This defines the deployment contract; it does not certify this development
computer or a physical robot as disconnected. The original acceptance criteria
in [the PRD](PRD.md) remain in force, including traffic inspection and inactive
radios during operation. TRA-35 remains In Progress until that evidence exists.

## Development and operation

Development may use the private GitHub repository, Linear and package registries
as allowed by [AGENTS.md](../AGENTS.md). Provision Python, locked dependencies,
models and calibration files before disconnecting. Record versions and hashes;
test from a complete local environment with `--offline --frozen`.

The deployed robot must perform sensing, inference, learning, persistence and
diagnostics without internet, cloud APIs, remote authentication or wireless
communications. There must be no runtime download, telemetry or cloud fallback.
Missing or invalid local assets must produce an explicit failure; they must not
trigger a network request or relax the independent safety controls. Dependency
installation and updates belong to a separate, stopped maintenance phase using
local wired or removable media, with integrity checks and rollback.

Deployment must disable or omit Wi-Fi, Bluetooth and other radios. Account for
OS services and drivers as well as application code. Updates and diagnostics
must not silently reactivate radios. Python monkeypatches and package-manager
offline flags are development checks, not deployment isolation controls.

## Data and storage

Current experiments generate synthetic ranges, energy, planar inertial readings,
actions and simulator audit truth. They contain no captured camera, microphone
or personal data. Preserve the frozen protocols, source hashes, compact results
and negative outcomes needed to reproduce the studies. Full traces and model
outputs use the ignored local paths in [.gitignore](../.gitignore); ignoring a
file only excludes normal Git staging, not cloud synchronization or forced adds.

Future real images, audio, locations, observations, learned representations and
memories must be treated as potentially sensitive. Do not enable raw real-media
retention by default. Each real-data collector must define its purpose, minimum
retained fields, byte/age quota, expiration and operator export/deletion procedure
before activation. Derived representations are not assumed anonymous. This
policy does not assert that these future controls are already implemented.

Operational data must stay on local, non-synchronized storage, outside OneDrive
or other backup/sync roots. Export only selected evidence through a deliberate
wired/removable-media operation; exclude credentials and raw personal captures.
The current checkout is under a directory named OneDrive. Synchronization status
was not inspected, so it is not approved as a deployment data location. No user
files or host settings were moved, deleted or changed for this audit.

The [memory prototype](memory.md) bounds each FIFO to 256 records in the frozen
study and each checkpoint to 1 MiB. Its JSON files are create-only and checked
for schema, encoder identity and SHA-256 integrity. They are not encrypted or
authenticated. Those bounds do not implement a total disk quota, retention
schedule or confidential storage. Do not overwrite scientific evidence or claim
secure erasure from a file deletion; real deployment storage needs its own
tested access, retention and recovery controls.

## Audit evidence and limits

Audit baseline: scientific source at `8906adc` (PR #11); this policy changes no
runtime code, dependencies or frozen results.

| Check | Observed evidence | Limit |
|---|---|---|
| Application source | No matches for the network/process primitives in the scoped search below in `d4x/`. | Text search cannot prove absence of indirect, native or future network calls. |
| Python tests | [Autouse fixture](../tests/conftest.py) rejects `socket.socket`, `socket.create_connection` and `socket.getaddrinfo`; PR #11 CI passed all 161 tests. | Active during test execution, not before fixture setup; does not cover a subprocess, native code, other processes or the OS. |
| Import probe | A fresh Python process imported all 18 `d4x` modules with those hooks blocked before import; zero calls reached the hooks. | The installed import paths were exercised; this is not a native-code, optional-feature or OS network audit. |
| Provisioning | [pyproject.toml](../pyproject.toml) and [uv.lock](../uv.lock) declare and pin the environment. Runtime dependencies are Gymnasium and NumPy. | A lockfile and hashes establish reproducibility, not dependency trust or network isolation. Review imports and optional features before deployment. |
| Persistence | Checkpoint corruption, record/byte quotas, create-only writes and exact recovery are tested. | Checksums do not establish origin, authorization or privacy; no physical power-loss certification. |
| Git hygiene | Secrets and full experiment/model output paths are ignored. Compact committed evidence is synthetic. | Git ignore rules do not stop OS backups, synchronization, manual exports or forced staging. |
| Deployment | Requirements above specify local data and inactive radios. | No packet capture, radio inspection or OS isolation test has been performed. No physical deployment is accepted. |

The passing CI is [run 45660425795](https://github.com/carloscastrillo/d4x/actions/runs/45660425795),
at commit `8906adcaaff11f809467dc609cfacbdfdac50e99`.

The pinned runtime inventory is Gymnasium 1.4.0 and NumPy 2.5.5, with
cloudpickle 3.1.3, farama-notifications 0.0.6 and typing-extensions 4.16.0.
The remaining locked packages are development tools or their dependencies.
Inspected Gymnasium's notification import and the installed Farama notification
module: the latter supplies static message data, not an HTTP client. Its name
alone does not establish telemetry. NumPy and optional Gymnasium features still
require deployment review; the socket probe is not a full dependency security
audit. The memory format uses JSON, not cloudpickle serialization.

Reproduce the scoped source/manifest checks from the repository root:

```powershell
rg -n 'socket|requests|httpx|urllib|urlopen|create_connection|subprocess|Popen|ctypes' d4x
rg '^name = ' uv.lock
uv run --offline --frozen pytest
```

For the first command, exit status 1 means no matching lines; an error is not a
clean result. Record the actual environment and test outcome when rerunning.
`uv --offline` only constrains uv's network use. The test fixture separately
constrains the three Python socket hooks; neither establishes an OS air gap.

Run this import probe in a fresh process using the provisioned Python. It reports
the module count and fails even if an imported dependency catches a blocked call:

```python
import importlib
import pkgutil
import socket

attempts = []


def denied(*args, **kwargs):
    attempts.append("blocked socket hook")
    raise AssertionError("network forbidden")


for hook in ("socket", "create_connection", "getaddrinfo"):
    setattr(socket, hook, denied)

import d4x

modules = sorted(m.name for m in pkgutil.walk_packages(d4x.__path__, "d4x."))
for name in modules:
    importlib.import_module(name)
assert not attempts, attempts
print(len(modules), len(attempts))
```

## Integration audit refresh — 2026-11-26

The scientific line through PR16/b03cb2a keeps the runtime inventory unchanged.
A fresh process executed the same pre-import denial probe above across all23
current D4X modules: zero blocked-hook attempts. The scoped source search again
returned exit1 (no matching primitives). [PR16 CI](https://github.com/carloscastrillo/d4x/actions/runs/45868753351)
passed226 tests101.66s, Ruff102 and strict mypy45. The18-module/161-test evidence
above remains the explicitly dated original baseline, not the current count.
These checks retain every OS/native/radio/storage limitation above; TRA-35 and
TRA-82 deployment acceptance are not promoted by the refresh.

## Locked WSL runtime validation — 2026-11-30

TRA-35 exercised the Linux runtime from a Git archive of
`f2b1e24afa6e116d045d6f0103eaffd0d5e25081`. The original `uv.lock` SHA-256 was
`3faf7ad1a69fec4908e33c5c28672dbd0461cb2a45540b833181738e8e640d38`.
The official uv 0.13.5 GNU x86-64 archive matched its published SHA-256,
`f68d291c75783122dad58ab77def0e13f3233f358731db5d6d7e8715603b928f`.
The files, cache, interpreter, virtual environment and test outputs lived
under one private directory on WSL `/tmp` (tmpfs).

To repeat, set `repo` to the local checkout and `uv` to the extracted binary
after verifying the [official uv archive checksum][uv-checksum]. Prepare the
environment with network access, then execute the tests inside a separate
network namespace:

```bash
set -euo pipefail
umask 077
run=$(mktemp -d /tmp/tra35-locked-test.XXXXXXXX)
mkdir "$run/source" "$run/tmp"
git -c safe.directory="$repo" -C "$repo" archive f2b1e24afa6e116d045d6f0103eaffd0d5e25081 |
  tar -x -C "$run/source"
sha256sum "$run/source/uv.lock"
export UV_CACHE_DIR="$run/cache" UV_PYTHON_INSTALL_DIR="$run/python"
export UV_PROJECT_ENVIRONMENT="$run/venv" TMPDIR="$run/tmp"
cd "$run/source"
"$uv" sync --frozen --python 3.12.10 --no-install-project

outer_net=$(readlink /proc/self/ns/net)
unshare --user --map-root-user --net bash -s -- "$outer_net" "$uv" "$run" <<'SH'
set -euo pipefail
outer_net=$1
uv=$2
run=$3
inner_net=$(readlink /proc/self/ns/net)
printf 'outer_net=%s\ninner_net=%s\n' "$outer_net" "$inner_net"
test "$inner_net" != "$outer_net"
ip -brief link
test "$(ip -o link show | wc -l)" -eq 1
test "$(ip -brief link show lo | awk '{print $2}')" = DOWN
test -z "$(ip -4 route show table all)"
test -z "$(ip -6 route show table all)"
"$uv" run --offline --frozen --no-sync python -m pytest -q \
  tests/test_gym_env.py tests/test_storage.py --basetemp "$run/pytest"
sha256sum "$run/pytest"/test_literal_wire_compatibilit0/bundle/*.json*
SH
```

The host and isolated processes reported `net:[4026531833]` and
`net:[4026532550]`, respectively. The isolated namespace had only loopback,
which was down, and both IPv4 and IPv6 route checks passed with empty tables.
The installed environment reported CPython 3.12.10, Gymnasium 1.4.0,
NumPy 2.5.5, cloudpickle 3.1.3, farama-notifications 0.0.6,
typing-extensions 4.16.0 and pytest 9.2.0.

All 28 targeted tests passed in 1.37 s. They covered the official Gymnasium
checker, four-step adapter/core parity with seed 42, and local bundle
write/read, checksum validation, corruption rejection and quotas. The literal
wire compatibility test produced these SHA-256 digests:

| File | SHA-256 |
|---|---|
| `manifest.json` | `d12bac28031b3523028234df3355d423d89fc0585492e881dfa41e3bb0a1e5f1` |
| `memory.json` | `9be4709eef311e8ebb913edfe9a39d29ed681e6c8a0110e86c2666aa2b8cf0e0` |
| `frames.jsonl` | `8403fbe81cbf9619ff5df7f0a3d5ee52d49a7dcc0087b5d2e527ccacf0bda0c0` |

This result covers the tested simulation and persistence paths in the isolated
Linux namespace. Deployment acceptance still needs traffic observation and
verification of OS services, storage controls and physical radio state on the
target platform. TRA-35 remains In Progress.

[uv-checksum]: https://github.com/astral-sh/uv/releases/download/0.13.5/uv-x86_64-unknown-linux-gnu.tar.gz.sha256

## Kernel network syscall trace — 2026-12-01

A defensive diagnostic on WSL Ubuntu 26.04.1 x86-64 traced an archive of
`7ff936703786884ac0af3889cbc409191456628e`, not the later source added to
this branch. `uv.lock` SHA-256 was
`3faf7ad1a69fec4908e33c5c28672dbd0461cb2a45540b833181738e8e640d38`.
The verified official GNU uv 0.13.5 archive, CPython 3.12.10 and locked
Gymnasium 1.4.0, NumPy 2.5.5 and pytest 9.2.0 were provisioned before
isolation. Ubuntu's configured archive supplied strace 6.19+ds-0ubuntu5 and
libunwind8 1.8.3-0ubuntu1, extracted locally without installation. Downloads
were enabled only for preparation. The private temporary directory contains
raw traces and synthetic checkpoints; do not commit them.

The outer and inner network namespace IDs were `net:[4026531833]` and
`net:[4026532627]`. The inner namespace had only `lo`, DOWN, and no IPv4 or
IPv6 routes. A separate local-only control created an AF_INET socket and
attempted to connect to 127.0.0.1:9: strace recorded `connect` returning
`ENETUNREACH` (101). Socket creation alone is not a connection. This validates
the tracer and the blocked local path, not external packet capture.

Two runs in separate temporary test directories each passed 14 parameterized
cases: Python/pytest startup and simulation imports, four-step adapter/core
simulation parity, local
checkpoint write/read and corrupt/unsupported/incomplete checkpoint rejection.
Each trace contained 16 successful process-exit records and **zero network
syscall records** (including socket/connect/send/receive and AF_UNIX or
NETLINK), after removing process IDs for counting. The test fixture also denies
three Python socket hooks; it does not prevent native direct syscalls, which
strace could observe in the traced process tree. `strace -f -e trace=network`
observes Linux network syscalls for those processes and descendants, not other
OS processes, traffic outside the namespace, unexercised paths, or physical
radios. A zero count is bounded evidence, not proof of no network behavior in
every configuration or deployed startup. TRA-35 remains open for target OS, radio and traffic
inspection.

Reproduce in one WSL shell, with `repo` set to the absolute Linux path of the
checkout and the exact source commit available. This creates a fresh private
`/tmp` directory and does not remove it; inspect and dispose of local artifacts
according to your retention policy. The temporary package download requires
configured Ubuntu repositories and network access. The uv archive digest is
also published at [the official release checksum][uv-checksum]. Run only on a
system where user/network namespaces and ptrace are permitted.

```bash
set -euo pipefail
umask 077
run=$(mktemp -d /tmp/tra35-trace.XXXXXXXX)
echo RUN=$run
mkdir "$run/source" "$run/tmp" "$run/pkg"
cd "$run"
curl -fsSLo uv.tar.gz https://github.com/astral-sh/uv/releases/download/0.13.5/uv-x86_64-unknown-linux-gnu.tar.gz
echo 'f68d291c75783122dad58ab77def0e13f3233f358731db5d6d7e8715603b928f  uv.tar.gz' | sha256sum -c -
tar xf uv.tar.gz
uv="$run/uv-x86_64-unknown-linux-gnu/uv"
cd "$run/pkg"
apt download strace=6.19+ds-0ubuntu5 libunwind8=1.8.3-0ubuntu1
for deb in ./*.deb; do dpkg-deb -x "$deb" "$run/strace"; done
export LD_LIBRARY_PATH="$run/strace/usr/lib/x86_64-linux-gnu"
strace="$run/strace/usr/bin/strace"
"$strace" --version | head -1
git -c safe.directory="${repo:?set repo to the checkout path}" -C "$repo" archive 7ff936703786884ac0af3889cbc409191456628e | tar -x -C "$run/source"
export UV_CACHE_DIR="$run/cache" UV_PYTHON_INSTALL_DIR="$run/python" UV_PROJECT_ENVIRONMENT="$run/venv" TMPDIR="$run/tmp"
cd "$run/source"
sha256sum uv.lock
"$uv" sync --frozen --python 3.12.10 --no-install-project
outer=$(readlink /proc/self/ns/net)
unshare --user --map-root-user --net bash -s -- "$outer" "$run" "$strace" <<'SH'
set -euo pipefail
outer=$1; run=$2; tracer=$3
inner=$(readlink /proc/self/ns/net)
printf 'outer=%s inner=%s\n' "$outer" "$inner"
test "$outer" != "$inner"
ip -brief link
test "$(ip -o link show | wc -l)" -eq 1
test "$(ip -brief link show lo | awk '{print $2}')" = DOWN
test -z "$(ip -4 route show table all)"
test -z "$(ip -6 route show table all)"
"$tracer" -f -e trace=network -o "$run/control" "$run/venv/bin/python" -c 'import socket; s=socket.socket(socket.AF_INET,socket.SOCK_STREAM); s.settimeout(1); result=s.connect_ex(("127.0.0.1",9)); print("control_connect_ex",result); assert result != 0'
cat "$run/control"
grep -E "connect\(.*127\.0\.0\.1.*ENETUNREACH" "$run/control"
for n in 1 2; do
  "$tracer" -f -e trace=network -o "$run/trace$n" "$run/venv/bin/python" -m pytest -q -p no:cacheprovider --basetemp "$run/test$n" tests/test_gym_env.py::test_adapter_matches_core_and_keeps_hidden_truth_out_of_observation tests/test_storage.py::test_literal_wire_compatibility_and_create_only_destination tests/test_storage.py::test_reader_rejects_corrupt_unsupported_and_incomplete_chunks
  sed -E 's/^[0-9]+ +//' "$run/trace$n" | sort | uniq -c
done
SH
```

## Acceptance still required

TRA-82 can use this policy as input, but it does not inherit a completed TRA-35
gate. Before deployment acceptance, record the artifact/dependency inventory,
startup and failure paths, OS services, storage paths and actual radio state.
Observe traffic during startup, representative operation, persistence, failures
and maintenance transitions; report interfaces, duration, instrumentation and
coverage. Demonstrate operation with external communication unavailable and
verify that no fallback or reactivation occurs. Perform this in the relevant
isolated test environment after its prerequisites, not by changing the owner's
development workstation during a simulation session.

The later end-to-end privacy/offline test (TRA-96) must independently exercise
the integrated system. These checks are separate from the
[physical safety protocol](safety/test-protocol.md), learned-policy performance
and flight gates. Reassess this policy when dependencies, sensors, persistence,
OS image or maintenance paths change; version the decision and evidence in LOG.
