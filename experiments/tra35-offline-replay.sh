#!/usr/bin/env bash
# Usage: bash experiments/tra35-offline-replay.sh PYTHON STRACE NEW_OUTPUT_DIR
set -euo pipefail
umask 077
test "$#" -eq 3
python=$(realpath -s "$1"); tracer=$(realpath "$2"); out=$3
repo=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
mkdir "$out"
out=$(realpath "$out")
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
mkdir "$work/source"
git -c safe.directory="$repo" -C "$repo" archive 25f5d32e8941572ef6acce2e9cc224d236391360 | tar -x -C "$work/source"
cd "$work/source"
echo '3faf7ad1a69fec4908e33c5c28672dbd0461cb2a45540b833181738e8e640d38  uv.lock' | sha256sum -c -
"$python" -E - <<'PY'
import copy, importlib.metadata as m, json, pathlib, sys
assert sys.version_info[:3] == (3, 12, 10)
for name, version in {'gymnasium':'1.4.0','numpy':'2.5.5','cloudpickle':'3.1.3','farama-notifications':'0.0.6','typing-extensions':'4.16.0','iniconfig':'2.3.1','librt':'0.17.0','mypy':'1.20.2','mypy-extensions':'1.2.0','packaging':'26.3','pathspec':'1.1.1','pluggy':'1.7.0','pygments':'2.21.0','pytest':'9.2.0','ruff':'0.17.6'}.items():
    assert m.version(name) == version, (name, m.version(name))
pins = {
 'model-progress-11.json':'21a8c6e9936b1b7c883a48f1d623c8e93f594ee1804b50e2ab5400e74b528503',
 'model-progress-22.json':'d4a0cfec0f920557eb743be2cca654f610247e61240f24e98e0cde6b1f905b24',
 'model-progress-33.json':'8f3d03af03a1c3a5ad9d9c76b15705ff1ee2b39e028ede517c598201860d88d8',
 'model-progress-44.json':'e790ca7bc54e74ae4e2ca397f1a9c66640e04beb7c4f984775a6716fda93f4f7',
 'model-progress-55.json':'23fc27bd019b854ba1ca5cbe22d38aed7ee97b3dc20f1d256f10d65c58466484',
 'model-uniform-11.json':'8872fa0c6bcfa82ca4ebc72f8eead90e97e255abf30b8f2decccbc4cd2bc0ede',
 'model-uniform-22.json':'4637076df02b9475ff0a59ba1c554e58341c5e885fe1f9fb5c2f859523157108',
 'model-uniform-33.json':'6a57ee93a24f0a0d5919710cbe3fb3e59c434640e5ef69d3f9860c590c1b755a',
 'model-uniform-44.json':'6432f072e7abc5e89329a2c7fe5706eceb11c04f7f5d4a4924ea954edb4e186a',
 'model-uniform-55.json':'6323eed4cf1ec96002b25a5bb01cd50cc7e90816684007064f6e6fe903d12e70',
}
path = pathlib.Path('experiments/session-08-reaching/manifest.json')
original = json.loads(path.read_text()); overlay = copy.deepcopy(original)
assert pins.keys() <= original['artifacts_sha256'].keys()
overlay['artifacts_sha256'].update(pins)
changed = {k for k in overlay['artifacts_sha256'] if overlay['artifacts_sha256'][k] != original['artifacts_sha256'][k]}
assert changed == pins.keys()
restored = copy.deepcopy(overlay)
for key in pins: restored['artifacts_sha256'][key] = original['artifacts_sha256'][key]
assert restored == original
path.write_text(json.dumps(overlay, indent=2, sort_keys=True) + '\n')
print('verified exactly ten Linux digest replacements')
PY
outer=$(readlink /proc/self/ns/net)
unshare --user --map-root-user --net bash -s -- "$outer" "$python" "$tracer" "$out" <<'SH'
set -euo pipefail
outer=$1; python=$2; tracer=$3; out=$4
test "$(readlink /proc/self/ns/net)" != "$outer"
test "$(ip -o link show | wc -l)" -eq 1
test "$(ip -brief link show lo | awk '{print $2}')" = DOWN
test -z "$(ip -4 route show table all)"
test -z "$(ip -6 route show table all)"
"$tracer" -f -e trace=network -o "$out/control.strace" "$python" -E -c 'import socket; s=socket.socket(); assert s.connect_ex(("127.0.0.1",9)) == 101'
grep -Eq 'connect\(.*127\.0\.0\.1.*ENETUNREACH' "$out/control.strace"
for n in 1 2; do
  "$tracer" -f -e trace=network -o "$out/run$n.strace" "$python" -E -c 'from pathlib import Path; import sys; from d4x.supervised_reaching import run; run(Path(sys.argv[1]))' "$out/run$n"
  (cd "$out/run$n" && sha256sum *.json > "$out/run$n.sha256")
done
cmp "$out/run1.sha256" "$out/run2.sha256"
for n in 1 2; do
  test "$(wc -l < "$out/run$n.sha256")" -eq 12
  test -s "$out/run$n.strace"
  if grep -Ev '^[0-9]+ +\+\+\+ exited with 0 \+\+\+$' "$out/run$n.strace"; then
    echo "unexpected trace record in run $n" >&2; exit 1
  fi
done
echo 'Both complete runs match; no network syscalls observed.'
SH
