# Session 19: compact depth in the ground simulator (TRA-46)

[Frozen protocol 9dd83cd](https://github.com/carloscastrillo/d4x/commit/9dd83cdc896d978592ae3ee60e0afbedeb093014)
was pushed before source work and outcome collection. TRA-44 supplies the
existing Frame contract. The first slice uses an ideal planar depth stripe.

## Results

The compact encoder keeps 9 of 17 rays. All five ADR0017 counterfactual pairs
retain identical original range/energy channels and equal executed actions.
The maximum normalized feature gap per pair ranges from 0.2753 to 0.4764,
above the frozen 0.125 floor in 5/5 pairs. Actual next central readings differ
by 0.55m. These are designed examples, with geometry used only for simulation.

In 20 standard reset scenes, each of six pure-turn probes starts from the same
scene state. The three predictors use identical angular interpolation and
nominal turn kinematics. They observe only their current depth profile and
requested action. The target is measured by the actual next simulator step.

| Profile | Next central range MSE (m²) |
|---|---:|
| Legacy 3 rays | 0.07182608 |
| Compact 9 rays | 0.00064890 |
| Raw 17 rays | 0.00027796 |

The compact profile cuts MSE by 99.10% and wins in 20/20 paired scenes against
legacy 3. Both frozen gates pass. Raw 17 retains lower error. Its improvement
shows the cost of discarding samples. The compact vector stores 47.06% fewer
values than the raw scan, while sampling still requires all 17 rays. The 120
probes are repeated within scenes. Seeds 24000–24019 are spent. No hyperparameter
was fitted or selected using them. Reserve 100–104 was untouched.

## Reproduce

```powershell
uv run --offline --frozen python -m d4x.vision --output experiments/runs/compact-depth
uv run --offline --frozen pytest tests/test_vision.py
```

Use a new output directory. The four deterministic artifacts contain the full
paired profiles, natural scene probes, metrics and hashes. [Report](report.json),
[manifest](manifest.json), [verification](verification.json). The replay tests
deny Python network access and verify source artifact hashes, exact replay,
fixed masks, an analytic obstacle distance, Frame transport, interpolation and
independent error recomputation.

The separate timing probe used 100 warmups, then seven 1,000-call batches on
Windows AMD64, Intel Family 6 Model 183, 24 logical CPUs, Python 3.12.10.
Each call scanned and encoded the same reset(24000) scene. Median batch average
was 148.58µs/call and the highest batch average was 171.80µs/call. The latter is
a batch statistic. It does not estimate worst individual call latency. Run
this Python block from the locked environment to reproduce the workload.

```python
import statistics
import time

from d4x.sim import GroundEnv
from d4x.vision import encode_depth, scan

env = GroundEnv()
env.reset(seed=24000)
for _ in range(100):
    encode_depth(scan(env), env.config.range_m, 0)
batches = []
for _ in range(7):
    start = time.perf_counter_ns()
    for _ in range(1000):
        encode_depth(scan(env), env.config.range_m, 0)
    batches.append((time.perf_counter_ns() - start) / 1_000_000)
print(statistics.median(batches), max(batches))  # microseconds per call
```

The encoder is fixed decimation. Results cover ideal rays and in-place turns
from reset. Translation, occlusion changes outside this setup, RGB, lighting,
physical latency and power, deployment and learned benefit still need evidence.
TRA-46 remains In Progress. TRA-51 still depends on its acceptance.
