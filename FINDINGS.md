# Learning mixture weights did not improve held-out ordering

The prospective reviewer-heldout study completed all 580 reviewer/profile cases, covering 58 reviewers, 477 expertise annotations and 18,410 unordered pair comparisons including expertise ties. It reuses released numerical model scores; it did not rerun the underlying neural models or recruit new reviewers.

The learned rank mixture has weighted pair loss **0.225061**, versus **0.221476** for the single model selected on the training folds. Lower is better. The primary difference is **+0.003585**, with conditional reviewer-cluster bootstrap 95% interval **[-0.010131, +0.019039]**. No improvement is demonstrated. Per-reviewer loss improves for 24 reviewers, worsens for 21 and ties for 13; these counts do not replace the preregistered weighted metric.

| Policy | Held-out weighted pair loss |
|---|---:|
| Learned mixture |0.225061|
| Training-selected single model |0.221476|
| Fixed equal mixture |0.216706|
| Fixed Specter2 max |0.221476|
| Fixed Specter+MFR |0.238386|
| Fixed TPMS |0.281058|
| Fixed ACL |0.295773|

Every training fold selects Specter2 max as its single-model control. Mixture weights in model order [Specter2 max, Specter+MFR, TPMS, ACL] are [3,0,1,0]/4 for folds 0,1,4; [2,1,1,0]/4 for fold 2; and [2,1,0,1]/4 for fold 3. They were selected from the frozen 35-point grid using training reviewers only. The fixed equal mixture has the lowest point loss among these displayed policies, but that does not rescue the learned-mixture hypothesis or establish a new uncertainty-qualified winner. No grid, split or scorer was changed after outcomes.

## A review queue remains a useful application, not a measured human improvement

At the predeclared 20% pair-review budget, the disagreement queue leaves oracle-corrected residual loss **0.155763**, versus **0.159874** for a selected-single-model-margin queue and **0.178244** for hash order. The disagreement-minus-margin contrast is **-0.004111**, with conditional reviewer-cluster interval **[-0.015039,+0.006726]**: uncertainty includes zero. Full registered 10%,20%,40% budgets are retained in results/summary.json.

These residuals assume that every selected pair is corrected perfectly. They are a retrospective oracle ceiling, not observed human feedback, new model predictions or a globally consistent repaired ranking. Equal-expertise pairs remain in the queue and consume review slots, because a deployed tool would not know those ties in advance. The interface can support a person reviewing a disagreement and saving their own notes; those notes must remain distinct from the recorded expertise annotations.

## What was independently checked

Protocol and runner commit **4fe17cd** preceded the first loss evaluation and weight fit. The first complete outcomes are preserved. An independent Fraction-based checker reconstructs all 18,410 pairs, all 175 training-grid candidates across five folds, all held-out exclusions, all review queues and all three bootstrap contrasts. The unchanged original scoring.py was actually called on 40 fixed-model/profile combinations with k=None, matching the independently reconstructed weighted metric to 1e-12. The source and numerical input hashes are bound in SOURCE_MANIFEST.json and freeze.json.

Bootstrap resamples keep each reviewer's ten profile versions together. Fitted weights remain fixed, so these intervals describe case composition conditional on this procedure; they do not include all uncertainty from retraining. The original self-reported convenience sample, historical profiles, selected rated papers and geographic/institutional concentration limit generalization. This sparse matrix does not support a claim about actual conference assignment quality or fairness.

The paper and source have some filtering and top-k reporting differences. Our cohort is explicitly all 58 reviewers and all 477 released annotations with complete coverage in the four selected score families. We do not silently remove records to match rounded published table values. We preserve the paper's half-loss convention for predicted ties and its distinct easy/hard accuracy convention.

Local website/native checks are complete, including all58 reviewer selectors, ten profile versions, all nine queue/budget settings, actual note persistence/Undo/export, real404/retry,390px phone, enlarged text and keyboard skip access. Publication evidence is recorded separately. No email or other outreach has been sent.
