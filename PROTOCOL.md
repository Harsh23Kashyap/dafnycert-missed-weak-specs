# PROTOCOL: can the mutation search estimate what it misses?

## Status at registration

UNRUN; locally frozen. Registered on 9 Dec 2026 before the primary cohort's per-operator records were tabulated. Before the seal only the development slice (Dafny-Synthesis, 218 methods) was scored; results/exposure-ledger.md lists everything seen. The extension has not run.

## Question

DafnyCert's weakness search (E1: every operator, no early stop) runs many mutation operators on each method. From the run's own records alone (which operators produced a mutant whose input search found a divergence, for which method), without the completed certificates, can one estimate how many weak specifications the search missed? This is Harsh's question 2: how to measure what a checker misses without the correct answers.

## Hypothesis

H1: on the Selection Set the bias-corrected Chao2 estimate of unseen weak specifications is below the true missed count (27 per the paper), and the shortfall is the class that no operator could expose. Class (a), reachable: the E1 record exists, its status is success, the input search found at least one admissible input and at least one mutant stayed alive. Class (b): every other missed method. Mechanism and outcomes O1 to O4 are in IDEAS.md and are scored exactly as under Primary endpoint.

## Data

- Artifact: Zenodo 10.5281/zenodo.23326759 (MIT). Image dafnycert-artifact.tar.gz, sha256 bf091e67997a2e01b4d4f905a2f2c3d80a0b55af41aea960510f4ac5d349ab7b, verified while streaming and unpacked natively by scripts/extract_image.py into cache/datasets/zenodo-23326759-dafnycert/image/rootfs/workspace.
- E1 records: `.cache/dafnycert_weak/*.json` with `run_options` equal to `--confirm-weak --gather-timing-data`. Per alive mutant, `witness_candidate_checks[].witness_found`; the operator is the three-letter code in the mutant file name. On the development slice these records give 217 of 218 methods and reproduce the paper's 50 of 51 weak detected.
- Truth: certified labels from the shipped certificate file names in `dataset/spec_certificates/<folder>/<stem>__<method>__<kind>.dfy` (`witness_weak` or `proved_strong`): Selection Set folder `Sample` (431 weak, 60 strong), Dafny-Synthesis four folders (51 weak, 167 strong).
- Table 5 runs: `results/dafnycert_20261004T081803`, `results/veriequiv_original_20261004T081813`, `results/proofPulse_20261004T081811`.

## Evaluation cohort

- Primary: all 491 Selection Set methods (rows), certified weak or strong, with or without an E1 record. The estimate uses only the E1 matrix; the truth enters only the endpoint. Fixed now; no method is dropped.
- Secondary: the 218 Dafny-Synthesis methods. Used before the seal as the development slice (pipeline check, operator rates for the power simulation), so its result is reported as development-exposed and does not count toward H1.
- Development slice used before the seal: Dafny-Synthesis only. Before the seal the Selection Set was touched only by a scan that counted cache records per run option and dataset (489 E1 records carry the Sample dataset) and by the shipped classification_overview.md (60 strong, 431 weak, 97 benchmark labels changed); no detection, Q1, Q2 or missed count for the Selection Set was computed or seen.

## Methods

- Occasions: the operators that generated at least one mutant for at least one method of the cohort (34 on the development slice). An operator detects a method when at least one of its mutants has `witness_found` true.
- Estimators (src/capture.py): bias-corrected Chao2 with Chao's variance and log-normal 95% interval; iChao2; first and second order incidence jackknife.
- File-cluster bootstrap: resample source files with replacement (methods in one file share a specification style and a task), 2,000 resamples for each of 5 seeds (20261209 to 20261213), pooled 2.5 and 97.5 percentiles for Chao2 and jackknife-1.
- Deployed-set check: the same estimators on the columns of the 12 deployed operators.
- Runner: `scripts/run_extension.py <run_name>` checks the seal, refuses an existing run directory, writes `results/extension/<run_name>/extension.json` and `progress.jsonl`.

## Control

- Jackknife-1 (Mh), the estimator recommended for four or more occasions by Briand et al. (IEEE TSE 2000), computed on the same matrix: the strongest equally informed alternative.
- Naive zero: what the tool reports today (no estimate of the missed count), error equal to the true missed count.

## Primary endpoint

Whether the Chao2 log-normal 95% interval for the unseen count contains the true missed count M (the certified-weak Selection Set methods with no E1 detection; the paper implies M = 27). Numerical target for O1: interval contains M and is no wider than 2M (54 if M = 27). Scoring, fixed now:
- O1: interval contains M and width at most 2M.
- Inconclusive: interval contains M and width above 2M.
- O2: interval entirely below M and contains the class (a) count.
- O3: interval entirely below M and does not contain the class (a) count.
- O4: interval entirely above M.
H1 is supported by O2, refuted by O1 or O4, and O3 refutes the mechanism part.

## Analysis plan

- Independent unit: the source file; methods within a file are clustered (bootstrap above). The Selection Set has 491 methods in fewer files; the count is reported.
- Minimum detectable effect and sample size: this is an estimation endpoint at a fixed cohort (491 methods, about 431 weak), not a test of a difference. The development-slice power simulation (results/dev/power_sim_ds_rates.jsonl; operator rates from the 51 Dafny-Synthesis weak methods; logit-normal ease with sigma 1, 2, 3; zero-probability share z = 0, 0.03, 0.05; 300 replicates each) gives median interval widths of 11.5 to 30.4 at n = 431 and M about 27, all under the 54 inconclusive bound, and separates the cases: with z = 0 the interval contains the truth in 64% to 87% of replicates; with z = 0.05 it lies below the truth in 87% to 93%. So the design resolves the endpoint at this cohort size.
- Discordant-pair floor: not applicable (no paired test).
- Equivalence margin for a tie between Chao2 and jackknife-1: absolute errors within 3 methods of each other.
- Comparison with the control: absolute error |estimate minus M| for Chao2, iChao2, jackknife-1, jackknife-2 and naive zero.
- Inconclusive also if the primary cohort's detected-weak count differs from the paper's 404 (see Failure handling).

## Secondary measures

- iChao2 and jackknife-2 point estimates and errors; bootstrap percentile intervals per seed and pooled.
- Class (a) and class (b) counts among the missed methods, and the list of missed methods.
- Detected methods whose certified label is strong (expected 0; any is a false witness to report).
- The deployed 12-operator restriction: detected count, true missed, and estimates.
- Dafny-Synthesis cohort, development-exposed: the same quantities (development run already gave M = 1, class (a) 1, Chao2 0 with interval 0 to 0, outcome O3; jackknife-1 0.97).
- Baseline (results/baseline/<run>): full Table 5 re-score against the reported counts and MCCs, and the 4,401-certificate recheck, via `scripts/run_baseline.py <run_name>`.

## Costs

- Extension: seconds of CPU (the development run of one cohort with 1,000 resamples took 12.7 s wall).
- Baseline re-score: seconds. Recheck of 4,401 certificates: the artifact README gives about 36 minutes on 12 x86 cores; expect 30 to 90 minutes on 12 workers here, run through `prt heavy`.
- Disk: unpacked workspace 1.8 GB in the shared cache; package outputs under 50 MB.

## Rerun tolerance

- Extension: deterministic given the seeds; a clean rerun must reproduce every number exactly (point estimates, bootstrap percentiles, outcome).
- Baseline re-score: exact. Recheck: identical PASS or FAIL per certificate between two runs; a difference is reported as load-dependent with both logs kept.

## Failure handling

- If the primary cohort's detected-weak count is not 404 or the certified-weak count is not 431, the runner records `stopped` and the primary outcome is inconclusive; the discrepancy is investigated in an AMENDMENT before any rerun.
- If any detected method is certified strong, it is reported and the primary analysis is repeated with it excluded, both reported.
- A failed run keeps its directory and logs; corrections go in AMENDMENT-<n>.md and a new run name.
- If the recheck cannot get the heavy lock in the execution stage, it stays unrun with its exact command; the re-score still runs (`--skip-recheck`).

## Validation scope

- Separately implemented: the scorer (src/rescore.py, src/table5.py) reimplements Table 5 from the paper's definitions rather than calling the artifact's `paper_replication` code; the estimators are written from the published formulas and unit-tested on hand-computed values and a simulation.
- Not validated here: the witness search itself (not rerun; its shipped outputs are taken as data), and the agent and manual certificates beyond the validator's checks.
- The capture-recapture model assumes a closed population and independent occasions; operators share inputs and code locations, so occasions are not independent. The result is about this checker on these benchmarks, not about industrial code.

## Unrun

- Everything under Methods and Secondary measures for the Selection Set (the extension) and the full-corpus baseline: `cd ../../toolkit && python3 -m prt heavy -- ./environment/.venv/bin/python ./scripts/run_extension.py primary-1` and `cd ../../toolkit && python3 -m prt heavy -- ./environment/.venv/bin/python ./scripts/run_baseline.py full-1`.
- The paid agent rerun (E6) and the from-scratch weakness search are out of scope.
