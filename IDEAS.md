# IDEAS

## Candidates

1. Estimate the weak specifications the mutation search misses, from its own records. Treat the 49 mutation operators of the E1 run as capture occasions and each certified-weak Selection Set method as an individual captured by an operator when that operator yields a verified divergent mutant. Estimate the unseen count with Chao2, iChao2 and the first and second order jackknife, and compare with the true 27 that the completed certificates reveal. Repeat on Dafny-Synthesis (51 weak, 50 found). Cost: minutes of CPU once the matrix is extracted.
2. Cross-fitted threshold for the mutation-score fallback. Figure 3 shows MCC 0.0968 at the deployed tau = 1 and 0.6955 at a threshold tuned on the same 324 methods. Choose tau on one half of the files and score it on the other half (repeated splits, file clusters), giving an honest estimate of what a tuned fallback would reach. Named fallback if candidate 1 lacks data.
3. Paired uncertainty for Table 5. The paper reports MCC points only. A file-cluster bootstrap interval for the DafnyCert minus VEB-Check MCC difference and a paired McNemar test on the methods both classify would say whether the 0.9004 versus 0.6569 ordering, and the smaller clean-subset gap (0.9226 versus 0.8837), survive file-level dependence.
4. Version stability of the certificates. Recheck all 4,401 certificates with stable Dafny 4.11.0 on arm64 instead of the unreleased 4.11.1 in the image and count verdict flips. Part of the baseline recheck; on its own it is a robustness note, not a finding.
5. Validator stress test. Apply small corruptions to valid certificates (an `assume` inside a filled region, an edited specification line, a swapped witness input, a `{:verify false}`) and measure how many the validator rejects. Tests the trusted-base claim V1 to V7.
6. Input-budget sensitivity of the witnesses. Rerun the divergence search for the alive mutants with 25, 50 and 100 of the 200 target inputs and count lost witnesses. Needs the Hypothesis harness from the image and hours of CPU; heavier than 1 to 5.

## Novelty check

Searched on 9 Dec 2026 for about 10 minutes (web search for capture-recapture and species estimation in testing, mutation against specifications, and later work on DafnyCert). Closest work:

- Briand, El Emam, Freimut, Laitenberger, "A comprehensive evaluation of capture-recapture models for estimating software defect content", IEEE TSE 2000, https://doi.org/10.1109/32.852741. Inspectors as occasions, defects as individuals, checked against known totals; recommends the Mh jackknife with four or more inspectors. Not about mutation operators or specifications.
- Roper, "Estimating Fault Numbers Remaining After Testing", ICST 2013, https://doi.org/10.1109/icst.2013.43. Testers and techniques as occasions; estimator accuracy depends on overlap patterns. Two occasions, seeded faults.
- Böhme, "STADS: Software Testing as Species Discovery", TOSEM 2018, https://dl.acm.org/doi/10.1145/3210309, and Böhme, Liyanage, Wüstholz, "Estimating residual risk in greybox fuzzing", FSE 2021, https://dl.acm.org/doi/10.1145/3468264.3468570. Chao and Good-Turing estimators over fuzzing inputs; adaptive bias makes them underestimate. Abundance over inputs, not incidence over operators.
- Amaral, Mendes, Campos, "MutDafny: A Mutation-Based Approach to Assess Dafny Specifications", ICSE 2026, https://dl.acm.org/doi/full/10.1145/3744916.3787816. Alive mutants as weakness signals with manual triage; no estimate of weaknesses missed.
- Silva, Amaral, Martins, Mendes, DafnyCert, arXiv 2611.15548v1 and artifact README (https://doi.org/10.5281/zenodo.23326759). Reports a bootstrap of operator selection and Transfer Set recall (91.6%), and a tuned but unadopted fallback threshold. No unseen-count estimate, no cross-fitted threshold, no intervals on MCC.
- Later work: a search for papers citing DafnyCert found only summaries and blog posts dated after 11 Nov 2026, none with a reanalysis.

Verdict: candidate 1 is not done in the paper or the closest work found. Applying incidence estimators to mutation operators is new as far as this search reached; the method itself is standard, so the contribution is the check against a fully certified ground truth.

## Chosen hypothesis

Candidate 1, with candidate 2 as the pre-named fallback if the E1 records lack per-operator witness outcomes.

Mechanism. A weak specification is missed when no operator in the run produces a verified mutant that diverges on a sampled admissible input. Two different causes produce a miss. (a) Low but nonzero capture probability: some operator could expose it, but only rarely (few operators apply, few inputs diverge). Chao2-type estimators extrapolate from methods captured by exactly one or two operators, so they can see this class. (b) Zero capture probability: no operator can expose it at all, for example when input generation finds no admissible input or no operator applies (Table 7 lists 107 no-input and 7 no-mutant cases in the corpus residue). Such methods leave no trace in the singleton and doubleton counts, so every incidence estimator misses them.

Hypothesis H1: on the Selection Set, the bias-corrected Chao2 estimate of unseen weak specifications is below the true 27, and its shortfall is explained by class (b): the estimate falls within the log-normal 95% interval of the number of missed specifications that had at least one admissible input and at least one mutant.

Outcomes that can be told apart:
- O1, estimator works: the Chao2 95% interval contains 27. The search's own records suffice to estimate its misses on this population.
- O2, lower bound with a mechanism: the interval lies below 27 and contains the class (a) count. Chao-type estimates are lower bounds here, and the gap is the zero-probability class that the records cannot see.
- O3, lower bound without the mechanism: the interval lies below both 27 and the class (a) count. The estimator underestimates even the class it should see, as with adaptive bias in fuzzing.
- O4, overestimate: the interval lies above 27.
- Inconclusive: the interval contains 27 but is wider than 0 to 54.
