# ADR 0019: certify paired predictive progress (TRA-55)

Status: proposed; publish before implementation, sampling or outcomes.
High-priority TRA-55 is In Progress and its dependency TRA-53 is Done. Stack on
PR15; do not change existing failed gates or promote the complete issue.

## Question and estimator

Can a measurement-derived loss-improvement signal distinguish a fitted mean's
reducible prediction error from the residual floor in the existing controlled
aliasing populations? This is a batch signal, not robot reward-policy validation
or an identification of physical aleatoric/epistemic uncertainty.

Reuse all five ADR0017 paired simulator transitions and its sigma0/0.03m
four-point equal-world/noise populations unchanged. Fit a constant conditional
mean using only sampled next-range targets for the common observable input.
The fitter receives no world/pose label, population mean or noise amplitude.
Repeated draws from designed populations are not independent procedural scenes.

Freeze old/new predictions before an independent iid validation sample. Normalize
three ranges by sensor_range=2m; predictions and targets must lie in[0,1]. For
sample y, define d(y)=MSE(old,y)-MSE(new,y). Its range width over the entire unit
cube is w=2*sum(abs(old-new))/3. Thus a one-sided lower confidence bound is

    LCB = mean(d) - w * sqrt(log(1/delta)/(2*n)).

Use max(LCB,0) as the candidate progress signal. The expected paired difference
cancels the common conditional variance term without needing its value. It does
not distinguish hidden-world aliasing from physical noise. The range derivation
is ours; the independent bounded-sum inequality is Hoeffding (1963), Theorem2,
[original paper](https://doi.org/10.1080/01621459.1963.10500830).
Adaptive model choice may use training samples; it must not inspect/reuse the
validation sample for fitting or selecting the two predictions being compared.
This API cannot enforce independence/stationarity; callers own those assumptions.

## Fixed experiment and controls

Five RNG seeds11,23,37,51,71; training prefixes4,16,64 of one64-draw sequence per
seed/case/noise; an independent512-draw validation sequence shared by the frozen
comparisons in that group. SHA256-domain separate train/validation RNG streams.
Record every sampled target and prediction, not just aggregate outcomes.

Compare each sample-fitted mean against (a) current-range persistence and (b)
the exact conditional-mean oracle as a negative control. The oracle is used only
as an explicitly labelled audit control; it is never supplied to the fitted mean
or estimator. Positive progress against that optimal oracle is a false claim.
A repeated-target sample mean is the learned model; no reservoir/encoder or
controller is retrained, and no complete curiosity/reward loop is implemented.

There are5*5*2*3*2=300 comparisons. Use per-comparison delta=0.05/300, covering the
whole frozen comparison family by a union bound (independence between comparisons
is not required). Each conditional iid validation sequence is independent of its
training sequence. Record exact finite-population gain separately as an audit
truth. No confidence claim outside these assumptions or this frozen family.

Functional gates: all bounds <= exact gain+1e-12, no positive certificate against
the mean oracle, and >=80% persistence comparisons at training64 certify positive
progress. Report failure without tuning. Also show residual MSE at the mean is
positive, while equal old/new predictions give zero signal. No claim that the
method knows whether that residual comes from noise or hidden state.

## Evidence and boundaries

Run twice offline, verify every artifact byte, source/protocol/lock/runtime hash,
and independent known-number loss/range identities. Test invalid shape/domain,
Boolean/nonfinite settings, identical predictions and create-only output. Log
actual results and limitations. No new dependency, hardware, natural holdout or
original reserve100--104 consumed. No learner/safety interface or prior benchmark
changes. TRA-55 remains In Progress until the broader uncertainty/reward-loop
and generalization acceptance is met.
