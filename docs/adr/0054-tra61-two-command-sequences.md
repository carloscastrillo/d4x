# ADR 0054: Two-command sequences from learner experience

Status: preregistered before implementation and held-out evaluation. Issue: TRA-61.

## Context and decision

Prior command-bank studies did not establish general skill discovery. Test whether a prospective composition of two individually executed learner commands improves six-tick sensory-effect targeting relative to repeating one command. This is a bounded simulator experiment, not evidence that the whole sequence was previously learned, skill discovery, physical safety, or general autonomy.

## Frozen protocol

- Use the existing reaching protocol and goals, learner seed 61, uniform curriculum, 400 attempts, and collection scenes 64700–64709. Extract the first seven unique eligible commands in encounter order using `experience_diversity.pool_from_attempts`: actual trace, constant executed command equal to parameters, attempt >= 320, exploitation draw >= 0.2, and a previous nonempty attempt. Stop if fewer than seven. All candidates come from this same pool, without tuning or extra candidates.
- Option i in the repeated arm executes command i for six ticks. Option i in the composed arm executes command i for three ticks then command (i+1) modulo seven for three ticks. The seven commands are distinct and the deterministic pairing is fixed before evaluation.
- Execute all seven options in each arm on the same TRAIN scenes 64800–64819. Record initial normalized ranges and the observed endpoint effect (final minus initial). Construct six common effect targets with the existing farthest selector, seed 61, from the concatenation of repeated-arm then composed-arm TRAIN effects in scene and option order. Both arms have the same number of training measurements and physical ticks.
- On each fresh TEST scene 64900–64919, obtain only its initial normalized ranges. For each option and arm, average endpoint effects from its three nearest TRAIN initial observations, sorting ties by training seed. Select the option whose predicted effect has smallest Euclidean distance to each common target, breaking ties by option index. Freeze all choices before any TEST outcome or auditor execution. No future measurements, test outcomes, or auditor information enter selection.
- Independently reset and execute each selected option for each target; also audit all seven options in each arm per TEST scene. Every tick passes through the existing independent simulator supervisor. Log proposed and executed commands, intervention, collision, energy and steps. An incident is any collision, supervisor result other than accepted, or fewer than six ticks. Equal candidate counts, targets, scenes, resets, measurements, and six physical ticks per complete rollout apply to both arms.
- Primary outcome: mean Euclidean endpoint effect-target error across six targets and 20 paired TEST scenes. Compute each scene's mean across targets and count strict composed-arm wins; ties are not wins. Gate passes only if composed error is at least 10% lower than repeated error, wins >=16/20, and selected incidents are zero in **both** arms. If the baseline error is zero, the improvement gate fails. Report all three conditions independently, including incidents for each arm and any imbalance in execution counts, steps, energy or safety interventions; do not hide negative results.

## Reproducibility and boundaries

Save learner attempts, pool and provenance, training observations, targets, choices and their SHA-256 commitment before evaluation, audit and selected traces, metrics, and source/configuration/environment hashes in a fresh output directory. Retain raw runs locally under ignored `experiments/runs/`; commit compact evidence and reproduction instructions under `experiments/session-34-command-sequences/`. Run two fresh complete canonical replays with socket creation/connect and DNS denied, compare deterministic evidence and report exact commands, hashes, checks and limitations. Tests must cover pairing, admissions, causal selection, supervisor invocation, budgets and gate boundaries. No test scene overlaps collection or TRAIN; reserved legacy scenes 100–104 and 28400–28439 are excluded. Freeze this document in its own commit before source or outcomes; publish that commit before running the experiment.

## Alternatives and consequences

A larger or tuned search and a learned sequence policy would change the question and budget. This test isolates a fixed recombination against a matched repeated-command control, but target construction from both arms' TRAIN effects may favor neither universally and does not measure naturally occurring task frequency. Six ideal simulator ticks and the existing safety supervisor do not validate physical behavior.
