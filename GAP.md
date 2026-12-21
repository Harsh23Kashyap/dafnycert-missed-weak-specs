# GAP: DafnyCert (arXiv 2611.15548v1)

## Demonstrated

- On 3,910 verified Dafny methods (VeriEquivBench 3,692, Dafny-Synthesis 218), DafnyCert certifies 3,570 (91.3%) automatically: 515 of 587 strong specifications and 3,055 of 3,323 weak ones (paper, RQ1 and Table 5). The other 340 are closed by an LLM agent (336) or by hand (4), and all 4,401 certificates (the 3,910 corpus methods plus 491 Selection Set copies) pass the same validator.
- Against the completed certified labels, DafnyCert scores MCC 0.9004 on all 3,910 methods (TP 3,286, FP 61, TN 526, FN 21 classified plus 16 unanswered), VEB-Check 0.6569 and ProofPulse 0.4881 (Table 5). The ordering holds on the 3,570-method clean subset (0.9226, 0.8837, 0.5228).
- The weakness search is a checker for weak specifications. On the 491-method Selection Set, the all-operator run with no early stop (E1) finds a witness for 404 of the 431 specifications certified weak (93.7%); the 12-operator cover keeps all 404 with 22.7% of the 112,734 mutants (Table 6). On the 2,841 weak Transfer Set specifications the 12 operators find 2,601 (91.6%, E9).
- Assumptions: methods are deterministic; the trusted base is the Dafny verifier, Z3, the compiler and its runtime precondition checks, and the validator. The recall numbers above are known only because every uncertified method was later certified by the agent or by hand ($90.09 for the agent run).

## Reproducible here

- Released-output replay: the artifact ships every run that the tables come from (`results/`, `.cache/`, `dataset/spec_certificates/`) and the scripts that rebuild the numbers (`paper_replication/tables.py`, `number.py`, `run_all.py`). Table 5 can be re-scored from the shipped per-method verdicts with an independent scorer, without Docker, after unpacking the image layers.
- Actual local execution: the validator can recheck certificates natively. Dafny 4.11.0 for arm64 macOS (bundled Z3 4.12.1, the paper's Z3 version) verifies and runs a test program on this laptop; the paper used Dafny 4.11.1, which is not a stable release, so any verdict flip is recorded. `dafny run` with the default C# target needs a .NET SDK that is not installed; the Python target works.
- Not reproducible here: the weakness search from scratch on the full corpus (more than a day on 12 workers, per the artifact README), and the paid agent run (E6).

## Weakness

- The paper measures what the mutation search misses only by completing the ground truth: 27 of 431 weak Selection Set specifications and 268 of 3,323 overall have no automatic witness, and this is known only after the agent and hand work. A user running DafnyCert on new code has no such completion, so the method gives no estimate of how many weak specifications remain among the methods it leaves uncertified.
- The fallback for uncertified methods is the mutation score at tau = 1, which reaches MCC 0.0968 on the 324 scored but uncertified methods; the better threshold (83%, MCC 0.6955) is tuned on the labels and is not adopted (Figure 3). So the paper leaves open how to judge the uncertified remainder without labels.
- The E1 run records, per method, which operators yield a verified divergent mutant (the operator cover is computed from exactly that matrix). These are repeated detection occasions on the same population, the setting in which capture-recapture estimates the number never detected. The paper does not use the matrix for that.

## Prior work

- Capture-recapture for undetected defects is old in software inspection: Briand, El Emam, Freimut and Laitenberger compared estimators on real inspection data and recommend the Mh jackknife (IEEE TSE 2000, https://doi.org/10.1109/32.852741); Petersson, Thelin, Runeson and Wohlin review ten years of it (JSS 2004, https://www.wohlin.eu/jss04-1.pdf). Roper applied it to faults remaining after testing, with testers and techniques as occasions (ICST 2013, https://doi.org/10.1109/icst.2013.43).
- Species estimation in testing: Böhme, STADS (TOSEM 2018, https://dl.acm.org/doi/10.1145/3210309) uses Chao-type estimators and Good-Turing for fuzzing; Böhme, Liyanage and Wüstholz show that blackbox estimators underestimate residual risk under adaptive bias (FSE 2021, https://dl.acm.org/doi/10.1145/3468264.3468570).
- Mutation against specifications: MutDafny (Amaral, Mendes, Campos, ICSE 2026, https://dl.acm.org/doi/full/10.1145/3744916.3787816) signals possible weaknesses by alive mutants and needs manual triage; IronSpec tests specifications by mutation and sanity checks (https://github.com/GLaDOS-Michigan/IronSpec).
- None of these estimates the number of weak specifications a mutation-based certifier misses, and none checks such an estimate against a fully certified ground truth. The DafnyCert paper itself reports a bootstrap of operator selection (macros only) and a held-out Transfer Set recall, not an estimate of the unseen count.

## Outcomes

- Useful: an estimator computed only from the E1 operator-by-method witness matrix whose 95% interval contains the true 27 missed Selection Set specifications, with a point error of at most 8 (30% of 27), or a clear, mechanism-backed failure: an interval entirely below 27 whose shortfall matches the count of missed specifications that no operator could expose (for example no admissible input or no mutants), which would show that Chao-type estimates are lower bounds for this checker and say by how much.
- Tie: an interval that contains 27 but is wider than 0 to 54, so it cannot tell "few missed" from "twice as many missed"; reported as inconclusive.
- Failure of the study: the E1 records lack per-operator witness outcomes, in which case the named fallback (a cross-fitted mutation-score threshold for the uncertified methods) replaces this design, decided before the seal.
- Baseline failure: the independent re-scoring of the shipped verdicts does not give MCC 0.9004, 0.6569 and 0.4881 to four decimals; that is reported as a discrepancy before any extension result.
