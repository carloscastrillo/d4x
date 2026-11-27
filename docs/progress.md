# Paired predictive progress

TRA-55, [ADR0019](adr/0019-paired-learning-progress.md),
[controlled result](../experiments/session-18-progress/RESULTS.md).

`d4x.progress.certify(old, new, targets, sensor_range, delta)` returns empirical
normalized MSE improvement, a one-sided lower bound and `max(0, lower_bound)`.
It measures evidence for an improvement between two fixed predictors. A positive
prediction residual alone supplies no progress signal. It is not an uncertainty
classifier, prediction interval, safe motor controller or deployed reward policy.

Normalize each three-range prediction/target by sensor_range. Within the unit
cube, the paired per-sample loss difference has width2*sum(abs(old-new))/3.
Subtract width*sqrt(log(1/delta)/(2*n)) from the empirical mean difference.
The expected difference cancels common conditional variance without estimating
its source. [Hoeffding1963](https://doi.org/10.1080/01621459.1963.10500830) provides
the independent bounded-sum inequality; the paired range calculation is derived
in ADR0019 and checked against all unit-cube corners.

```python
import math

from d4x.progress import certify

# Independent constant measurements: a small, exact API arithmetic example.
result = certify((2, 2, 2), (0, 0, 0), ((0, 0, 0),) * 32, 2, math.exp(-4))
assert result["empirical_gain"] == 1
assert result["lower_bound"] == result["progress_signal"] == 0.5
```

The caller must freeze old/new predictions before drawing independent iid
validation targets. Adaptive fitting/selection must use separate training data.
The API validates finite ranges, shapes and bounded measurements; it cannot
check independence, stationarity or data provenance. Correlation, distribution
shift or selecting predictors after seeing validation invalidates this bound.
For multiple/adaptive decisions, allocate a valid joint error budget first.
The frozen study uses0.05/300 and the specified300 comparisons only.

`run` fits sample means from prefixes4/16/64 and then draws validation512 from
separate SHA256 RNG domains. It reuses exactly the existing designed populations;
no oracle/world label enters fitting. The exact mean/risk appears only as a
negative audit control. Preserve complete samples/predictions and source hashes.
Zero certified progress is an abstention from an improvement claim; it does not
prove a task solved, a safe action or an absence of novelty. Integration into an
actual reward loop and broader TRA-55 acceptance remain separate work.
