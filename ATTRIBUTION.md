# Attribution and boundaries

Ivan Stelmakh, John Wieting, Sarina Xi, Graham Neubig and Nihar B. Shah. *A Gold Standard Dataset for the Reviewer Assignment Problem.* Transactions on Machine Learning Research, 2025. Paper: https://arxiv.org/abs/2303.16750v2 . Official source: https://github.com/niharshah/goldstandard-reviewer-paper-match , revision00296730e3ebe058c7b4cc567cd52208ca80735c.

Original expertise annotations are CC BY4.0 under the scope and exclusions in third-party/annotation-DATA-LICENSE.md. Attribution, license identification and the fact that we transformed the data into quarter-unit ratings, aliases and rank-comparison records are retained. Reviewer aliases reflect a frozen hash ordering, not a quality rank. Semantic Scholar identifiers are source pointers, not additional rights to third-party content.

The original software is MIT; its complete notice is in third-party/source-MIT-LICENSE.txt. The source scoring function is acquired and called locally without modification; newly written independent checks reconstruct its full weighted pair metric. The repository does not redistribute the source's third-party paper abstracts, parsed text, biographies or multi-gigabyte metadata corpus. The numerical projection retains only rated-paper identifiers, expertise annotations and released numerical model scores for those rated pairs. It is a source-bound numerical reanalysis, not new neural inference.

Weighted rank aggregation, reviewer-heldout validation, uncertainty-based triage and cluster bootstrap are established methods. No claim of algorithmic novelty is made. Oracle-assisted pair correction is a diagnostic ceiling and must not be described as actual human feedback or a new global assignment algorithm.
