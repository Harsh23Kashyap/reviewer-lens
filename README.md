# Reviewer Lens

A held-out study of reviewer-expertise score mixtures, with a practical desk for inspecting disagreements and keeping local review notes.

The learned mixture did **not** improve the primary metric: weighted pair loss0.225061 versus0.221476 for the training-selected single model; difference+0.003585, conditional reviewer-bootstrap interval[-0.010131,+0.019039]. The secondary oracle-queue comparison is also uncertain. All fixed controls, the frozen35-point grid and the first complete outcomes are retained. See FINDINGS.md.

This is a new numerical analysis of released model scores, not fresh neural inference or a global reviewer-assignment system. It uses58 reviewers,477 original expertise annotations and ten profile versions per reviewer. Entire reviewers are held out together. Manual notes in the website are separate from the original self-reported expertise and the hypothetical perfect corrections used by the oracle diagnostic.

## Reproduce the analysis

Use Python3.11 and requirements.txt in a separate environment. Acquire the official source at the revision in SOURCE_MANIFEST.json into sources/upstream. `prepare.py` constructs the already-hashed numerical input; do not replace it with another source revision. Run `python study.py` only in a fresh reproduction checkout: it refuses to overwrite the first outcomes. Then run `python check_study.py`. The independent checker reconstructs ranks, pair costs, all five fits, all queues and bootstrap arithmetic with Fraction calculations. The runner also actually calls the unchanged original scoring.py on40 fixed-model/profile combinations.

For a release without the third-party source corpus, `python check_study.py --release` checks the frozen numerical inputs and saved outcomes but explicitly skips local source-file hashes. Run `python project.py`, `node check_browser.mjs` and `python check_release.py` for website projections, actual packet-export logic and the runtime allowlist. The public source and annotation notices are in ATTRIBUTION.md and third-party/. No abstracts, biographies or parsed paper text are redistributed.

## Use the review desk

Serve website/ over HTTP. Select a reviewer and profile version, compare the registered queue rules/budgets, reveal recorded expertise, save a local note or preference, Undo it and export the exact source-bound packet. Loading failures hide stale comparisons. Reviewer packets are compressed and hash-checked in the browser. The app does not call a model, upload notes or send messages.

Local scientific, projection and native interaction checks are complete; hosted publication evidence is recorded separately in the campaign tracker. Manual spoken-screen-reader, exhaustive contrast, OS reduced-motion and Lighthouse checks are not claimed. The storage-unavailable fallback exists in code but has not been independently forced through the native browser.
