# Can a small score mixture transfer to an unseen reviewer?

Prospective protocol. Freeze this document, numerical input, runner, independent checker and manifest before evaluating any new losses or fitting weights. Published paper results have been read; no proposed-study performance has been computed.

## Evidence and scope

Use all 58 reviewers and 477 original expertise annotations in the released repository at 00296730e3ebe058c7b4cc567cd52208ca80735c. Use the ten existing title/abstract profile versions for four score families: Specter2 max (`spector2_max`), Specter+MFR, TPMS and ACL, in that order. Require complete coverage of every annotation in all 40 files; missing/nonfinite scores are a technical failure, not grounds to select a more favorable subset. The input preparation has checked this schema and hashed every selected source file without computing losses.

These are released numerical model scores, not fresh neural executions. We will reproduce their source metric and conduct a new held-out rank-aggregation analysis. The cohort is the notebook's all-58 title/abstract set, not a claim to reproduce every paper table's filtering exactly. Do not pool its profile versions as independent people. Do not construct global reviewer assignments from the sparse rated-paper matrix.

## Fixed split and candidate

Sort participant IDs by SHA256(`reviewer-mixture-v1:` + ID), assign folds by sorted position modulo 5. Entire reviewers, all their ratings and all ten profile versions stay together. For each held-out fold, fit on the other four folds only. Reviewer aliases R01–R58 reflect hash order, not quality or rank.

Within each reviewer's rated-paper set and each profile version, convert each model's scores to average tied ranks, with larger better. Use twice the rank: 2*count(strictly lower) + count(equal)-1. Candidate scores are a nonnegative weighted sum of these integer ranks. Weights are four nonnegative integers summing to 4, divided by 4: exactly 35 fixed simplex points. Fit by minimizing the training sum of weighted pair errors across all ten profile versions. Ties choose fewer nonzero weights, then lexicographically prefer larger early-model weights. No extra optimization, model selection, held-out tuning or alternative grids after seeing results.

Primary control: a single score family selected on the same training folds from the four simplex endpoints, with the same deterministic tie rule. This is a stronger comparator than a weak constant. Also report all four fixed single models and the fixed equal mixture; the latter is one of the 35 points, but is not fitted. This is established rank aggregation applied to a small released dataset, not an algorithmic-novelty claim.

## Primary metric and uncertainty

Use the paper's full weighted Kendall pair loss (k=None), summed over reviewers before normalization. True expertise gaps weight errors; predicted ties receive half loss. Equal-expertise pairs contribute zero. Quarter-unit expertise and half-loss costs permit exact integer numerators: cost = gap_in_quarters * (2 if wrong, 1 if predicted tie, 0 if correct), denominator = 2*sum(gaps_in_quarters). Preserve all individual pairs, including zero-gap ones.

Primary contrast is cross-fitted mixture loss minus training-selected single-model loss, averaged over the ten released profile versions. Lower is better. Report per-reviewer paired components, all five fitted weight vectors, gains/losses/ties, all controls, easy/hard pair accuracy and prediction ties. Original source compute_kendall_tau with k=None must match each fixed model's exact reconstructed loss on all ten versions (absolute tolerance 1e-12). A difference from rounded paper tables is a documented cohort/version result, not repaired by changing the cohort.

Use 10,000 paired reviewer-cluster bootstrap resamples, seed 20261212, percentile 95% intervals. Keep each reviewer's profile versions together. Fitted folds/weights remain fixed during this bootstrap, so it summarizes held-out case composition conditional on the fitted procedure and does not cover full retraining uncertainty. This convenience sample and its self-reported labels do not establish general conference quality or assignment fairness.

## Secondary application diagnostic, explicitly an oracle ceiling

Evaluate a within-reviewer/profile pair-review queue at 10%, 20% and 40% of all unordered paper pairs, budget ceil(fraction*pair_count). Include equal-expertise pairs in the available queue and charge them a slot: a deployed system cannot know those ties before review.

Candidate queue: model-sign disagreement first (range of the four signs, high first), then smallest absolute cross-fitted mixture margin, then SHA256 of reviewer ID, profile replicate and sorted paper IDs. Control queue: smallest absolute margin of the training-selected single model, then the same hash. Random control: hash order. No expertise label or gap is used to select the queue. Compute remaining weighted pair loss if the chosen pairs were perfectly corrected; this is retrospective oracle-assisted repair potential, not actual human feedback, a new model prediction or a globally consistent repaired ranking. Report all three budgets; 20% is the predeclared secondary comparison, with no preferred-budget selection afterward.

The application will let someone inspect these numerical disagreements and record/export their own review notes. Local notes must be separated from recorded expertise and measured outcomes. Never display an oracle correction as an actual professor/user judgment or claim a paper's scientific quality from an expertise rating.

## Gates, preservation and independent checks

Before the real run: exact synthetic ordering fixtures (perfect, reverse, ties and zero-gap) must pass; source hashes, folds, full input coverage and tie rules must pass. The first real run writes one complete raw outcome file and preserves it. Stop on technical failure; preserve failures and require a dated amendment for any scientific change. Do not rerun for a better result. No paid APIs, model inference, human subject recruitment or outreach is part of this study.

A separate checker must reconstruct pair costs with Fraction arithmetic, enumerate all 35 training candidates independently, verify all five fits and training exclusions, reproduce queues without consulting label-derived priorities, verify bootstrap values and check every raw projection. Independently compare fixed-model aggregates with unchanged original scoring.py. Publish only after checks pass, with negative results and all stronger controls prominent. Website deployment, native interactions, mobile/keyboard/error/export checks and publication byte verification are separate gates; unperformed screen-reader/contrast/performance tests remain explicit.
