# BASELINE_FIDELITY

Written on 9 Dec 2026 before any baseline command ran. The baseline is the paper's own pipeline output, checked two ways: an independent re-scoring of the shipped per-method verdicts (released-output replay) and a native recheck of shipped certificates with the validator (actual local execution). Before the seal both run on the development slice only: the 218 Dafny-Synthesis methods and their certificates. The full corpus runs after the seal, under PROTOCOL.md.

## Reported

- Table 3 (Section 5.1): Dafny-Synthesis 218 methods, 167 strong, 51 weak; corpus 3,910, 587 strong, 3,323 weak.
- Table 4 (RQ2): certified labels differ from the benchmark's for 20 of 218 Dafny-Synthesis methods (19 strong to weak, 1 weak to strong).
- Artifact README Section 4.4 and expected_output/step2_comparison.md (shipped column): on Dafny-Synthesis, 160 strong and 50 weak certified automatically, 8 uncertified; 218 of 218 runs succeed, 0 time out.
- Table 5 (RQ1), full corpus: DafnyCert weak Cert 3,055, Heur 292, strong Cert 515, Heur 32, TP 3,286, FP 61, TN 526, FN 21, Unk (0, 16), MCC all 0.9004, clean 0.9226; VEB-Check TP 3,087, FP 108, TN 453, FN 0, Unk (26, 236), MCC 0.6569, clean 0.8837; ProofPulse TP 2,873, FP 167, TN 412, FN 393, Unk (8, 57), MCC 0.4881, clean 0.5228; clean subset 3,570 methods. Weak is the positive class; an unanswered method counts as FP if certified strong and FN if certified weak.
- Section 5.1 and artifact README Section 4.3: all 4,401 certificates are valid (4,401 of 4,401).

## Ours

- Scorer: written here from the paper's definitions (MCC with unanswered methods folded into FP or FN), reading the shipped run JSON and the shipped certificates' file names for the truth labels. It does not import the artifact's `paper_replication` code; that code is run separately as a cross-check. (Erratum, 12 Dec 2026: the cross-check did not run until fix round 1; see the full-corpus verdict below.)
- Recheck: the artifact's `scripts/validate_spec_certificate.py`, run natively under Python 3.12 in a uv environment instead of the Docker image, with stable Dafny 4.11.0 for arm64 macOS (bundled Z3 4.12.1) instead of Dafny 4.11.1 (an unreleased build) on x86-64. If the validator's `dafny run` step uses the C# target, the run needs either a .NET 8 SDK or the Python target; whichever is used is recorded as a setting difference.
- Hardware: Apple M4 Pro, 14 cores, versus a 16-core Intel Core Ultra 9 285H. Verdicts do not depend on time (Z3 resource limit, no clock), so timings are not compared.
- Slice: Dafny-Synthesis only (218 methods) before the seal.

## Tolerance

Fixed before running.

- Development slice, re-scoring: the truth counts (167 strong, 51 weak), the changed-label count (20; 19 and 1) and the automatic counts (160, 50, 8) must match exactly. Any difference is a discrepancy to explain before the seal.
- Development slice, recheck: every Dafny-Synthesis certificate must pass with the artifact's validator. Version flips under Dafny 4.11.0 are allowed up to 2 of the slice's certificates (1%), each one listed with its error; more than that, or any failure that is not a version or toolchain effect, is a discrepancy.
- Full corpus (after the seal): every Table 5 count must match exactly and each MCC must match to 4 decimals; the 3,570 automatic certificates and the clean subset of 3,570 must match exactly; the recheck must pass 4,401 of 4,401 allowing at most 44 (1%) version flips, each listed.

## Verdict

Development slice, 9 Dec 2026.

- Re-scoring (released-output replay, src/table5.py, output results/dev/table5_dafny_synthesis_slice.json): truth 218 methods, 51 weak and 167 strong, exact. DafnyCert certified 160 strong and 50 weak, with 8 heuristic answers (5 weak, 3 strong) for the uncertified methods, exact against the shipped 160, 50 and 8. Within tolerance. On this slice DafnyCert scores MCC 0.9513 (TP 51, FP 4, TN 163, FN 0), VEB-Check 0.7631 (TP 51, FP 20 plus 4 unanswered, TN 143, FN 0) and ProofPulse 0.3846 (TP 13, FP 3, TN 164, FN 38), so the paper's ordering holds on the 218 methods. The paper gives no per-dataset Table 5 rows, so these three values have no reported counterpart. The 20 changed labels were read from the shipped classification_overview.md, not recomputed.
- Full shipped DafnyCert run, answer tiers only (no scoring): 3,055 sure_weak, 515 sure_strong, 292 possible_weak, 32 possible_strong and 16 error, which equal Table 5's Cert., Heur. and Unk. columns.
- E1 records on the slice: 50 of 51 weak methods detected, as the paper reports (RQ3: the added operators are needed for 8 of the 50 Dafny-Synthesis witnesses); no strong method is detected.
- Recheck (actual local execution): the three README example certificates (two Dafny-Synthesis strong, one weak) PASS natively with Dafny 4.11.0 arm64, Z3 4.12.1 and .NET SDK 8.0.425, matching expected_output/step3_validate_three.log (3 of 3 valid). The full slice recheck (218 certificates) was queued behind the shared heavy lock at 02:05 and had not started when this stage closed; it is listed as unrun in CONTINUATION.md with its exact command, and its result goes here when it finishes.
- Decision: re-scoring within tolerance; recheck partial (3 of 218), no discrepancy so far.

Full corpus, released-output replay (results/baseline/full-1/table5.json), 9 Dec, with the fix round 1 entry of 12 Dec.

- Within tolerance: all 30 Table 5 counts exact; MCC over all methods to 4 decimals (0.9004, 0.6569, 0.4881); 3,570 automatic certificates exact.
- Outside tolerance on 9 Dec: the clean subset had 3,578 methods against 3,570, and ProofPulse clean MCC was 0.5230 against 0.5228. This was a tolerance failure.
- Closed on 12 Dec: the artifact's `paper_replication/rq1_matrix.py`, run natively, also intersects the `dafnycert_strong` run and drops methods with an error record. Applying that filter removes 8 methods, all certified weak and all with status `error` in that run, and gives 3,570 methods with clean MCC 0.9226, 0.8837 and 0.5228, exact to 4 decimals (results/baseline/paper-replication-crosscheck/). The artifact's `tables.py`, run without `--write`, prints the reported table from the shipped macros.
- Recheck of the 4,401 certificates: unrun.
