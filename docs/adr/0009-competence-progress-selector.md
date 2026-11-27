# ADR 0009 — bounded competence-progress goal selection

2026-11-25, TRA-59. Freeze with `experiments/competence.toml` before benchmark
outcomes. This delivers a selector contract and controlled mathematical
validation; actual goal-reaching policy learning remains TRA-60.

References: [Baranes/Oudeyer 2013](https://arxiv.org/abs/1301.4862) studies active
inverse-model learning using goal competence progress; [Forestier et al. 2022](https://www.jmlr.org/papers/v23/21-0808.html)
describes self-generated goals and curriculum learning. We implement a small
positive-progress heuristic, not either complete architecture or their claims.

## Contract and fixed algorithm

Input is an integer goal ID from the caller's candidate batch and a finite
competence score in [0,1], measured after an attempt. Goal vectors, scene truth,
action selection and physical safety are outside this class. The caller must
define competence before trials; prediction error alone is not competence.

Store at most 2*window=40 latest scores per goal. Before every goal has 40,
sample uniformly among the least-observed goals. Then compare the means of
the newest and preceding twenty observations. Priority is
max(0, mean_new - mean_old - 2*sqrt(var_new/20 + var_old/20)), using sample
variances. This empirical variance penalty is a heuristic, NOT a confidence
bound for adaptive/correlated outcomes or proof against all noisy distractions.
Negative progress receives no exploitation priority; forgetting recovery is
not solved. Sample proportional to positive priorities with 20% uniform
exploration; fall back to uniform when all priorities are zero.

Random and error-seeking controls have the same forced initial observations,
score histories, budget and exploration. Error-seeking weights are 1 minus
recent mean competence. Seeds control independent selection and outcome
domains. Bounded history prevents memory growing with attempts. No dependency.

## Controlled validation, fixed before outcomes

Five seeds 11/22/33/44/55, 800 attempts per selector, six mathematical arms:
already mastered (1), impossible (0), independent uniform noise, fast skill
min(practices/200,1), slow skill min(practices/400,1), and decreasing score
max(1-practices/200,0). These are test fixtures, NOT a catalog of robot behaviors.
The two increasing arms provide known latent competence. Noise outcomes are
paired across strategies by seed, arm and visit index; selection RNG is separate.

Compare final mean competence of the two increasing arms, allocation counts,
noise fraction, per-seed results and a complete attempt log. Preregistered
limited gate: progress selector's seed-mean increasing-arm competence exceeds
uniform by >=0.1 AND its noise allocation is at most uniform+0.05. Report
error-seeking results without selecting a winner from outcomes. No tuning.

Tests independently check positive/zero/negative progress, variance penalty,
bounded history, warm-up, seeded replay and rejection of malformed feedback.
Run the full benchmark twice with sockets/DNS denied and compare all artifacts.
Persist protocol/source/artifact hashes and the attempt log in ignored runs;
keep compact report/manifest versioned. No learned robot capability, noisy-TV
immunity, goal reachability or physical gate can follow from this synthetic gate.
