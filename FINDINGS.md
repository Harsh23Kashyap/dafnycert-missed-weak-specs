# Findings

Study of Silva, Amaral, Martins and Mendes, "DafnyCert: Certifying Specification Strength in Dafny" (arXiv:2611.15548v1), using the released artifact (Zenodo 10.5281/zenodo.23326759, MIT). Question: from the weakness search's own records, without the finished certificates, can one estimate how many weak specifications the search missed?

## Primary result

On the 491-method Selection Set (298 source files), 431 methods are certified weak. The E1 weakness search (34 mutation operators that produced a mutant in this cohort, no early stop) finds a witness for 404 of them, as the paper reports, and for 0 methods certified strong. It misses 27.

The answer depends on which operators count as capture occasions. The same 404 detections give a Chao2 estimate of 6.9 unseen weak specifications with all 34 operators and 26.9 with the 12 operators the tool deploys.

- Sealed primary endpoint, 34 operators: Chao2 6.9, nominal log-normal 95% interval 1.9 to 25.5 (width 23.6), file-cluster bootstrap 1.3 to 23.7 (10,000 resamples over 5 resampling streams). The interval lies below 27 and contains the class (a) count of 10, which is outcome O2 under the locally hash-sealed protocol.
- Sealed secondary measure, the 12 deployed operators: Chao2 26.9, nominal 95% interval 12.0 to 60.2. Scored with the same rubric, this is O1: the interval contains 27 and its width of 48.3 is within the 2M limit of 54. The protocol says O1 refutes H1. It defines O1 to O4 for the primary endpoint only, so this scoring of the secondary measure is an extension of the protocol, but under it the two sealed measurements disagree. H1 is therefore not settled by this study.
- AMENDMENT-2, Part A (hash-sealed before it ran): all 4,194,304 operator sets that contain the deployed 12 and lie inside the 34. Every one keeps all 404 detections, so the missed count stays 27 and the class (a) count stays 10. Chao2 ranges from 3.5 to 37.2 (median 10.0; 2.5th to 97.5th percentile 4.6 to 22.0). The interval contains 27 in 2,666,177 of 4,194,304 sets (63.6%), and 2,633,250 (62.8%) score O1. Coverage of 27 falls with set size: 100% at 12 and 13 operators, 92.0% at 16, 75.1% at 20, 51.9% at 26, 28.0% at 30 and 0% at 34. The sealed reading rule A (operator-set dependent if under half score O1) is not triggered. The by-size trend is descriptive, and the overall share is dominated by sizes 20 to 26, which hold most of the sets.
- AMENDMENT-2, Part B: 100,000 random draws of 12 of the 34 operators (99,992 distinct sets). None keeps all 404 detections (the most is 403), so no random set of 12 is a cover like the deployed one. The interval contains the draw's own missed count in 30,909 of 100,000 draws (30.9%, Wilson 95% 30.6% to 31.2%), and Chao2 falls below the draw's own missed count in 98.7%. The median error is minus 30.75 against a median missed count of 44. The deployed 12 have an absolute error of 0.15; 47 of 100,000 draws (0.047%) do as well or better. Their single-operator count Q1 of 38 sits at the 95.8th percentile of the draws. The sealed reading rule B is triggered: the deployed-12 O1 is a property of that chosen cover, not of using 12 occasions. The cover was picked so that all 404 stay detected with few operators, and that tends to leave many methods caught by a single operator: Q1 is 38 for the deployed set against a median of 25 in the random draws.

All intervals here are nominal and conditional on the chosen operator set and on the capture model. They are not calibrated coverage: the file-cluster bootstrap does not carry dependence between operators, and no interval carries uncertainty over which operators count as occasions, which the sweep shows moves Chao2 from 3.5 to 37.2. The resampling streams resample one fixed E1 search; they are not fresh search runs.

Of the 27 missed methods, 10 are in class (a) and 17 in class (b), 2 of them with no E1 record at all. Class (a) is an operational state from this one search run: an E1 record exists, its status is success, the input search found at least one admissible input and at least one mutant stayed alive. It is not a measured capture probability, so "reachable" here means reachable in that run's terms.

## Control beside it

Same 34-operator matrix, same 27 missed methods. Absolute error against 27:

- Naive zero (the tool reports no estimate of what it missed today): 27. This is the tool's current output, a floor rather than a competing estimator.
- Chao2: estimate 6.9, error 20.1.
- iChao2: estimate 8.8, error 18.2.
- First-order jackknife, the control named in the sealed protocol: estimate 12.6, error 14.4, file-cluster bootstrap 5.8 to 20.4.
- Second-order jackknife: estimate 15.7, error 11.3.

The sealed protocol fixes a tie margin of 3 methods between Chao2 and the first-order jackknife. The first-order jackknife's error is 5.7 smaller than Chao2's, outside that margin, so on this cohort at 34 operators the control beats Chao2. All five fall short of 27, and neither bootstrap interval (Chao2, first-order jackknife) reaches it. At the deployed 12 the order reverses: Chao2 is 26.9 and the first-order jackknife 34.8, which overshoots 27.

## Reproduction of the paper's Table 5

Released-output replay: a scorer written here from the paper's definitions (weak is the positive class, and an unanswered method counts as FP when certified strong and FN when certified weak) re-scored the shipped DafnyCert, VEB-Check and ProofPulse runs on 3,910 methods (3,323 certified weak).

- All 30 reported counts (answer tiers, confusion cells and unanswered methods for 3 systems) match exactly, among them DafnyCert TP 3,286, FP 61, TN 526, FN 21 and 16 unanswered weak methods.
- MCC over all methods matches to 4 decimals: DafnyCert 0.9004, VEB-Check 0.6569, ProofPulse 0.4881.
- DafnyCert certifies 3,570 of 3,910 methods (91.3%), as reported.
- Clean subset. Our scorer's first clean subset had 3,578 methods against the reported 3,570, and ProofPulse scored 0.5230 against the reported 0.5228. That broke the tolerance fixed in advance (the clean subset must match exactly), and it is now closed. The artifact's own `paper_replication/rq1_matrix.py`, run natively, builds the clean subset across four runs, including the `dafnycert_strong` run, and drops any method with an error record in any of them. Loading that run and applying the same filter removes exactly 8 methods, all certified weak, each with status `error` in the `dafnycert_strong` run: ClosestNode, FillDist and FindClosest (veribench_Hard task 2277), ComputeSubtreeSums and MaxXor (task 2479), StringIndices (task 3093), SuggestedProducts (veribench_Medium task 1268) and MinValidStrings (task 3291). On the resulting 3,570 methods our scorer gives 0.9226 for DafnyCert, 0.8837 for VEB-Check and 0.5228 for ProofPulse, which matches the paper to 4 decimals. The artifact's script prints the same 3,570 and the same three values to 3 decimals.
- The artifact's `paper_replication/tables.py`, run without `--write`, prints the Table 5 LaTeX with the reported values. It fills cells from the shipped `numbers.tex` macros, so it confirms that the printed table equals the shipped macros; the recomputation is the `rq1_matrix.py` run above. Outputs are in results/baseline/paper-replication-crosscheck/.

On the 218 Dafny-Synthesis methods the same scorer matches the shipped automatic counts exactly (160 strong, 50 weak, 8 uncertified) and gives MCC 0.9513 for DafnyCert, 0.7631 for VEB-Check and 0.3846 for ProofPulse. The paper reports no per-dataset rows, so these have no reported counterpart.

## Checks on the primary result

- Second implementation of the primary run (imports nothing from the study code): 126 of 126 checks pass on the run record. It rejects 19 of 19 planted corruptions and accepts 2 of 2 benign changes. Its own bootstrap gives 1.32 to 23.71 for Chao2.
- Second implementation of AMENDMENT-2: it rebuilds the 491 by 34 matrix from the raw E1 JSON rather than from the run record, recomputes all 4,194,304 supersets by a different method and replays the 100,000 random draws. 34 of 34 checks pass, 12 of 12 planted corruptions are rejected (3 of them on the raw inputs) and 2 of 2 benign controls are accepted. A separate stream of 100,000 draws gives a Part B share of 0.31085 against 0.30909, inside the 0.01 tolerance fixed before the draw.
- Second implementation of the Table 5 re-score: 49 of 49 checks pass and 8 of 8 corruptions are rejected.
- Clean rerun from a fresh environment built from the lock file: 3,304 fields compared across the primary, AMENDMENT-2 and Table 5 runners, 0 differences. The earlier rerun of the primary run alone compared 309 fields, also with 0 differences.

## What failed or did not hold

- The two sealed measurements disagree: O2 at 34 operators, O1 at the deployed 12. The superset sweep gives every outcome between them depending on the operator set, so the primary O2 does not support H1 on its own.
- Part C of AMENDMENT-2, a held-out test on the Transfer Set (240 misses) and the full corpus (268), could not run. The shipped 12-operator records stop at the first confirmed witness in 2,922 of 3,355 veribench records, so per-operator detection counts are cut at 1 to 3 by the search itself and Chao2 on them would count stopping, not capture.
- Dafny-Synthesis (218 methods, used for development before the seal, so it does not count toward the hypothesis): 50 of 51 weak methods detected and 1 missed, which is in class (a). Chao2 is 0 with interval 0 to 0 (outcome O3), an interval that excludes the one real miss. With one miss the cohort cannot say how often this happens. Its second-order jackknife of 0 is truncated at 0; the raw value is -3.56 (error 4.56 rather than 1.0). The run record applies this truncation, which the protocol does not state, so it is a post hoc convention.

## Limits

- Capture-recapture assumes a closed population and independent occasions. Mutation operators share inputs and code locations, so occasions are dependent. In the development-slice simulation (src/power_sim.py, output results/dev/power_sim_ds_rates.jsonl, 300 replicates per setting), operator heterogeneity alone, with no unreachable methods, put the Chao2 interval below the truth in 13% to 36% of replicates. So an interval below 27 that contains 10 agrees with the unreachable-method reading but does not prove it.
- One primary cohort: 491 methods in 298 files, 27 missed. The result covers this checker on these benchmarks only and says nothing about industrial code.
- The witness search was not rerun. Its shipped records are taken as data.
- Dafny 4.11.0 arm64 replaces the paper's 4.11.1 build, which matters only for the certificate recheck below.

## Unrun

- Recheck of all 4,401 shipped certificates with the artifact's validator (30 to 90 minutes). Command: `cd ../../toolkit && python3 -m prt heavy -- ./scripts/validator_env_a1.sh dataset/spec_certificates --concurrency 12`.
- Recheck of the 218 Dafny-Synthesis certificates: the first attempt exited 1 (`ModuleNotFoundError: psutil`). Command, from the package root: `scripts/validator_env_a1.sh dataset/spec_certificates/dafny_synthesis__RQ1-GPT4 dataset/spec_certificates/dafny_synthesis__RQ2-GPT4 dataset/spec_certificates/dafny_synthesis__RQ3-GPT4 dataset/spec_certificates/dafny_synthesis__RQ3-PaLM2 --concurrency 12`.
- AMENDMENT-2 Part C (Transfer Set held-out test): needs a fresh all-operator weakness search with no early stop on the Transfer Set; no command prepared.
- The paid agent rerun and a from-scratch weakness search are out of scope.
