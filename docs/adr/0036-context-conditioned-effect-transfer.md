# ADR 0036: context-conditioned effect transfer (TRA-61)

Status: frozen before implementation or outcomes, 2026-11-28. Base:
`93ceea9442e36164247e2afc1641db948d2382e4`. Simulation only.

## Question and limits

Test whether conditioning short, fixed simulator options on the current three
range readings improves matching an unlabeled sensory-effect target over a
context-blind selector. This isolates one proposed explanation for TRA-61's
poor open-loop transfer. It is an empirical lookup baseline, not a learned
policy, useful skill, general skill discovery or autotelic goal generation.
No pose, geometry, goal label, goal tag, or evaluation outcome may enter model
fitting or option selection. The unchanged simulator safety supervisor remains
in the execution path.

## Frozen data and candidates

Use ordinary independent `GroundEnv` resets with TRAIN seeds 29700--29719 and
TEST seeds 29800--29819. No other study or reserved seeds are inputs. Each
episode consists of the seven existing `reachability_audit.RICH` wheel command
pairs, each executed for exactly six simulator ticks from a fresh reset of that
seed. Record the initial three normalized ranges, normalized final-minus-initial
range effect, executed controls, steps, collision, safety status and energy for
each option. Any simulator termination before six ticks is an incident; do not
continue that option. Do not fit on TEST data.

From the 140 TRAIN outcomes, select six observed effect targets using the
existing `goals.select_goals(..., count=6, seed=61, strategy="farthest")` on
the three-dimensional normalized effect vectors, in fixed seed-then-option
order. Preserve selected indices and exact vectors. Freeze targets and all
trained selector arrays before opening TEST outcomes.

## Selectors and paired evaluation

For each TEST seed, obtain the initial three normalized ranges from reset. For
each of the six frozen targets, each selector commits to one of the same seven
fixed options using only its frozen TRAIN data and this initial observation;
break ties by option index. The blind selector predicts each option effect by
its pooled TRAIN mean. The contextual selector predicts each option effect by
the mean of that option's three TRAIN outcomes with nearest initial range
triples (Euclidean distance in normalized range space; ties by TRAIN seed then
option index). The negative control uses the same contextual estimator and
budget, but TRAIN context/effect associations are shuffled by permuting the 20
TRAIN scene contexts as groups with `numpy.random.default_rng(6101)`. Reuse this
single scene permutation for all seven options and targets, and keep each
outcome attached to its original option identity; never permute motor command
identity or individual rows. For equal distances, order by permuted context
seed, then original effect seed, then option index. Select the option whose
predicted effect has minimum Euclidean distance to target.

Before any TEST option outcome is replayed, write `choices.json` and a separate
`commitment.json` containing its SHA-256 hash, covering every selector's choice
for every (seed, target). An independent evaluator then replays all
seven options from the same TEST reset state for audit; only the already
committed choice contributes to that selector's outcome. Each selected command
is executed for six ticks from a fresh reset of that TEST seed under the
unchanged safety supervisor. No selector may observe any TEST option effect or
revise a choice.

## Outcomes and gate

Per selector, report chosen target-to-executed-effect Euclidean errors, their
mean, per-seed mean, paired scene wins/losses/ties versus blind using strict
mean error comparison, chosen-option incidents, and secondary per-target
success at maximum absolute effect error <=0.15, raw simulator steps and
energy. Report all seven effects for every TEST scene separately as auditor
evidence; they never feed choices. Run all committed selected replays separately
from the seven-option auditor replay and report their actual simulator execution
counts and steps separately. An incident is any selected replay with a
collision, rejected/clipped safety decision, or fewer than six executed steps.

Primary gate: contextual mean target error is at least 10% below blind mean,
contextual has strictly lower per-scene mean error in at least 16/20 TEST
scenes, and contextual has no more selected incidents than blind. The shuffled
context control must not also meet both error criteria; if it does, reject the
causal interpretation and do not accept the primary gate. If blind mean error
is zero, relative improvement is undefined and the primary gate fails. No
threshold or selector changes after TEST choices or outcomes are seen.

## Reproduction and interpretation

Run two fresh full replays with Python socket creation, connection and DNS
denied; outputs must match byte for byte on the locked platform. Preserve raw
replays in ignored `experiments/runs/` directories until review. Commit compact
results, source/protocol/lock/runtime and artifact hashes, a focused regression
test, and the dated `LOG.md` outcome. The result is limited to seven fixed
wheel commands, six ticks, three normalized range values and these natural
simulator reset distributions. It establishes neither physical safety nor
physical transfer, learned useful skills, full skills, autonomous goal
generation or generalization beyond this test.
