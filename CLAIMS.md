# Claims

Every sentence and number intended for the site or the email, with its evidence label and where it comes from. Machine-readable copy: claims.json. Revised 12 Dec 2026 in fix round 1: C3, C5, C6, C8 to C10, C12, C16, C17 and C19 reworded; C21 to C28 added..

## C1

On the 491-method Selection Set (298 source files), 431 methods are certified weak, and the E1 weakness search finds a witness for 404 of them, so it misses 27.

- Label: clean rerun
- Evidence: results/extension/primary-1/extension.json#/selection_set/methods, results/extension/primary-1/extension.json#/selection_set/files, results/extension/primary-1/extension.json#/selection_set/certified_weak, results/extension/primary-1/extension.json#/selection_set/detected, results/extension/primary-1/extension.json#/selection_set/true_missed
- Display values: 491, 298, 431, 404, 27

## C2

The search uses 34 mutation operators that produced a mutant in this cohort, and it finds a witness for 0 methods certified strong.

- Label: clean rerun
- Evidence: results/extension/primary-1/extension.json#/selection_set/all_operators/T, results/extension/primary-1/extension.json#/selection_set/detected_strong
- Display values: 34, 0

## C3

With all 34 operators as capture occasions, Chao2 estimates 6.9 unseen weak specifications (nominal 95% log-normal interval 1.9 to 25.5, width 23.6, conditional on the operator set), entirely below the 27 actually missed.

- Label: clean rerun
- Evidence: results/extension/primary-1/extension.json#/selection_set/all_operators/chao2_unseen, results/extension/primary-1/extension.json#/selection_set/all_operators/chao2_lognormal_lo, results/extension/primary-1/extension.json#/selection_set/all_operators/chao2_lognormal_hi, results/extension/primary-1/extension.json#/selection_set/true_missed
- Display values: 34, 6.9, 95%, 1.9, 25.5, 23.6, 27

## C4

A file-cluster bootstrap with 10,000 resamples over 5 resampling streams of one fixed search gives 1.3 to 23.7 for Chao2.

- Label: clean rerun
- Evidence: results/extension/primary-1/extension.json#/selection_set/bootstrap_chao2/pooled_2.5, results/extension/primary-1/extension.json#/selection_set/bootstrap_chao2/pooled_97.5, results/extension/primary-1/extension.json#/selection_set/bootstrap_chao2/resamples, results/extension/primary-1/extension.json#/seeds
- Display values: 10,000, 5, 1.3, 23.7

## C5

Of the 27 missed methods, 10 are in class (a), reachable in the operational terms of that one search run, and 17 are not (2 of the 17 have no E1 record); the 34-operator interval contains the 10.

- Label: clean rerun
- Evidence: results/extension/primary-1/extension.json#/selection_set/missed_reachable_class_a, results/extension/primary-1/extension.json#/selection_set/missed_unreachable_class_b, results/extension/primary-1/extension.json#/selection_set/methods_without_e1_record
- Display values: 27, 10, 17, 2, 34

## C6

Under the locally hash-sealed protocol's rubric, the 34-operator primary endpoint is outcome O2.

- Label: clean rerun
- Evidence: results/extension/primary-1/extension.json#/selection_set/outcome, PROTOCOL.md
- Display values: 34, O2

## C7

Absolute error against 27: naive zero 27, Chao2 20.1, iChao2 18.2 (estimate 8.8), first-order jackknife 14.4 (estimate 12.6, bootstrap 5.8 to 20.4), second-order jackknife 11.3 (estimate 15.7).

- Label: clean rerun
- Evidence: results/extension/primary-1/extension.json#/selection_set/abs_error, results/extension/primary-1/extension.json#/selection_set/all_operators/ichao2_unseen, results/extension/primary-1/extension.json#/selection_set/all_operators/jack1_unseen, results/extension/primary-1/extension.json#/selection_set/all_operators/jack2_unseen, results/extension/primary-1/extension.json#/selection_set/bootstrap_jack1
- Display values: 27, 20.1, 18.2, 8.8, 14.4, 12.6, 5.8, 20.4, 11.3, 15.7

## C8

Restricted to the 12 deployed operators, the same 404 detections give Chao2 26.9 (nominal 95% 12.0 to 60.2) and first-order jackknife 34.8; single-operator detections are 38 there against 13 with 34 operators.

- Label: clean rerun
- Evidence: results/extension/primary-1/extension.json#/selection_set/deployed_12_operators/estimates, results/extension/primary-1/extension.json#/selection_set/all_operators/Q1
- Display values: 12, 404, 26.9, 95%, 12.0, 60.2, 34.8, 38, 13, 34

## C9

On Dafny-Synthesis (218 methods, development-exposed), 50 of 51 weak methods are detected and 1 is missed, and Chao2 is 0 with interval 0 to 0 (outcome O3), an interval that excludes the one real miss; one miss is too few to say how often this happens.

- Label: clean rerun
- Evidence: results/extension/primary-1/extension.json#/dafny_synthesis
- Display values: 218, 50, 51, 1, 0, O3

## C10

The second-order jackknife on Dafny-Synthesis is truncated at 0, a post hoc convention the protocol does not state. Its raw value is -3.56, which gives an error of 4.56 rather than 1.0.

- Label: separately implemented local validation
- Evidence: results/extension-validation.json#/conventions_found/jackknife2_truncation
- Display values: 0, -3.56, 4.56, 1.0

## C11

A second implementation passes 126 of 126 checks on the primary run record, rejects 19 of 19 planted corruptions and accepts 2 of 2 benign changes. Its own bootstrap gives 1.32 to 23.71.

- Label: separately implemented local validation
- Evidence: results/extension-validation.json#/n_checks, results/extension-validation.json#/corruption_tests, results/extension-validation.json#/benign_controls, results/extension-validation.json#/recomputed
- Display values: 126, 19, 2, 1.32, 23.71

## C12

A clean rerun from a fresh environment compared 3,304 fields across the primary, AMENDMENT-2 and Table 5 runners with 0 differences; the earlier rerun of the primary run alone compared 309 fields with 0 differences.

- Label: clean rerun
- Evidence: results/rerun.json#/n_compared, results/rerun.json#/differences, results/rerun.primary-1.json#/n_compared, results/rerun.primary-1.json#/differences
- Display values: 3,304, 0, 309, 2

## C13

Re-scoring the shipped runs on 3,910 methods (3,323 certified weak) reproduces all 30 reported Table 5 counts exactly, including DafnyCert TP 3,286, FP 61, TN 526, FN 21 and 16 unanswered weak methods.

- Label: released-output replay
- Evidence: results/baseline/full-1/table5.json#/n_truth, results/baseline/full-1/table5.json#/truth_weak, results/baseline/full-1/table5.json#/rows/DafnyCert, results/baseline/full-1/table5.json#/differences_from_paper
- Display values: 3,910, 3,323, 30, 3,286, 61, 526, 21, 16

## C14

MCC over all methods matches to 4 decimals: DafnyCert 0.9004, VEB-Check 0.6569, ProofPulse 0.4881.

- Label: released-output replay
- Evidence: results/baseline/full-1/table5.json#/rows/DafnyCert/mcc, results/baseline/full-1/table5.json#/rows/VEB-Check/mcc, results/baseline/full-1/table5.json#/rows/ProofPulse/mcc
- Display values: 4, 0.9004, 0.6569, 0.4881

## C15

DafnyCert certifies 3,570 of 3,910 methods (91.3%), as the paper reports.

- Label: released-output replay
- Evidence: results/baseline/full-1/table5.json#/rows/DafnyCert/weak_cert, results/baseline/full-1/table5.json#/rows/DafnyCert/strong_cert
- Display values: 3,570, 3,910, 91.3%

## C16

With the artifact's clean-subset filter applied, clean-subset MCC matches to 4 decimals: DafnyCert 0.9226, VEB-Check 0.8837, ProofPulse 0.5228. Without the dafnycert_strong run, our first clean subset had 3,578 methods against 3,570 and ProofPulse scored 0.5230, a tolerance breach now closed.

- Label: actual local execution
- Evidence: results/baseline/paper-replication-crosscheck/clean_subset_check.json#/mcc_clean_on_filtered, results/baseline/paper-replication-crosscheck/clean_subset_check.json#/after_dafnycert_strong_filter, results/baseline/full-1/table5.json#/clean_subset, results/baseline/full-1/table5.json#/rows/ProofPulse/mcc_clean
- Display values: 4, 0.9226, 0.8837, 0.5228, 3,578, 3,570, 0.5230

## C17

The 8 extra methods are exactly those with an error record in the artifact's dafnycert_strong run, all certified weak; the artifact's own rq1_matrix.py, run natively, prints the same clean subset of 3,570.

- Label: actual local execution
- Evidence: results/baseline/paper-replication-crosscheck/clean_subset_check.json#/dropped, results/baseline/paper-replication-crosscheck/clean_subset_check.json#/our_clean_subset, results/baseline/paper-replication-crosscheck/rq1_matrix.stdout.txt
- Display values: 8, 3,570

## C18

On the 218 Dafny-Synthesis methods the scorer matches the shipped automatic counts (160 strong, 50 weak, 8 uncertified) and gives MCC 0.9513 for DafnyCert, 0.7631 for VEB-Check and 0.3846 for ProofPulse.

- Label: released-output replay
- Evidence: results/dev/table5_dafny_synthesis_slice.json#/rows
- Display values: 218, 160, 50, 8, 0.9513, 0.7631, 0.3846

## C19

In the development-slice simulation (src/power_sim.py, 300 replicates per setting), operator heterogeneity alone put the Chao2 interval below the truth in 13% to 36% of replicates, so the class (a) match agrees with the unreachable-method reading without proving it.

- Label: authored diagnostic
- Evidence: results/dev/power_sim_ds_rates.jsonl, src/power_sim.py
- Display values: 300, 13%, 36%

## C20

The recheck of all 4,401 shipped certificates with the artifact's validator has not run.

- Label: unrun
- Evidence: AMENDMENT-1.md, results/dev/recheck_ds/validator.log
- Display values: 4,401

## C21

The first-order jackknife's error (14.4) is 5.7 below Chao2's (20.1), outside the sealed tie margin of 3 methods, so on this cohort at 34 operators the control beats Chao2.

- Label: clean rerun
- Evidence: results/extension/primary-1/extension.json#/selection_set/abs_error/jack1_unseen, results/extension/primary-1/extension.json#/selection_set/abs_error/chao2_unseen, PROTOCOL.md
- Display values: 14.4, 5.7, 20.1, 3, 34

## C22

Scored with the same rubric, the sealed 12-operator secondary measure is O1: its interval contains 27 and its width of 48.3 is within the 2M limit of 54. The protocol defines the rubric for the primary endpoint only, and says O1 refutes H1, so the two sealed measurements disagree.

- Label: clean rerun
- Evidence: results/extension/amendment-2-1/amendment2.json#/part_a_supersets/endpoints/deployed_12/outcome, results/extension/amendment-2-1/amendment2.json#/part_a_supersets/endpoints/deployed_12/chao2_lognormal_lo, results/extension/amendment-2-1/amendment2.json#/part_a_supersets/endpoints/deployed_12/chao2_lognormal_hi, PROTOCOL.md
- Display values: 12, O1, 27, 48.3, 2, 54

## C23

Across all 4,194,304 operator sets that contain the deployed 12, the same 404 detections give Chao2 from 3.5 to 37.2 (median 10.0); the nominal interval contains 27 in 63.6% of them, falling from 100% at 12 operators to 0% at 34.

- Label: clean rerun
- Evidence: results/extension/amendment-2-1/amendment2.json#/part_a_supersets/overall/sets, results/extension/amendment-2-1/amendment2.json#/part_a_supersets/overall/chao2_percentiles, results/extension/amendment-2-1/amendment2.json#/part_a_supersets/overall/share_interval_contains_M, results/extension/amendment-2-1/amendment2.json#/part_a_supersets/by_size/12/share_interval_contains_M, results/extension/amendment-2-1/amendment2.json#/part_a_supersets/by_size/34/share_interval_contains_M
- Display values: 4,194,304, 12, 404, 3.5, 37.2, 10.0, 27, 63.6%, 100%, 0%, 34

## C24

Coverage of 27 by set size: 92.0% at 16 operators, 75.1% at 20, 51.9% at 26 and 28.0% at 30; overall 62.8% of the sets score O1, so the sealed reading rule A is not triggered.

- Label: clean rerun
- Evidence: results/extension/amendment-2-1/amendment2.json#/part_a_supersets/by_size/16/share_interval_contains_M, results/extension/amendment-2-1/amendment2.json#/part_a_supersets/by_size/20/share_interval_contains_M, results/extension/amendment-2-1/amendment2.json#/part_a_supersets/by_size/26/share_interval_contains_M, results/extension/amendment-2-1/amendment2.json#/part_a_supersets/by_size/30/share_interval_contains_M, results/extension/amendment-2-1/amendment2.json#/part_a_supersets/overall/share_O1, results/extension/amendment-2-1/amendment2.json#/reading_rules/A_operator_set_dependent
- Display values: 27, 92.0%, 16, 75.1%, 20, 51.9%, 26, 28.0%, 30, 62.8%, O1

## C25

Of 100,000 random 12-operator draws, none keeps all 404 detections; the nominal interval contains the draw's own missed count in 30.9% (Wilson 95% 30.6% to 31.2%), and the deployed set's error of 0.15 is matched or beaten by 0.047% of draws, so the deployed-12 O1 is a property of that chosen cover (sealed reading rule B).

- Label: clean rerun
- Evidence: results/extension/amendment-2-1/amendment2.json#/part_b_random_12/draws, results/extension/amendment-2-1/amendment2.json#/part_b_random_12/draws_keeping_all_404/draws, results/extension/amendment-2-1/amendment2.json#/part_b_random_12/all_draws/share, results/extension/amendment-2-1/amendment2.json#/part_b_random_12/all_draws/share_wilson95, results/extension/amendment-2-1/amendment2.json#/part_b_random_12/deployed/abs_error, results/extension/amendment-2-1/amendment2.json#/part_b_random_12/deployed_position/share_draws_abs_error_at_or_below, results/extension/amendment-2-1/amendment2.json#/reading_rules/B_property_of_chosen_cover
- Display values: 100,000, 12, 404, 30.9%, 95%, 30.6%, 31.2%, 0.15, 0.047%, O1

## C26

Second implementations: the AMENDMENT-2 check rebuilds the 491 by 34 matrix from raw E1 JSON and passes 34 of 34 checks, rejecting 12 of 12 planted corruptions; the Table 5 check passes 49 of 49 and rejects 8 of 8.

- Label: separately implemented local validation
- Evidence: results/amendment-2-validation.json#/n_checks, results/amendment-2-validation.json#/corruption_tests, results/table5-validation.json#/n_checks, results/table5-validation.json#/corruption_tests
- Display values: 491, 34, 12, 49, 8

## C27

The held-out Transfer Set test (240 misses; 268 on the full corpus) did not run: 2,922 of 3,355 shipped 12-operator records stop at the first confirmed witness.

- Label: unrun
- Evidence: AMENDMENT-2.md, results/extension/amendment-2-1/amendment2.json#/part_c_transfer_set/ran
- Display values: 240, 268, 2,922, 3,355, 12

## C28

All intervals are nominal and conditional on the chosen operator set and the capture model; the file-cluster bootstrap does not carry dependence between operators.

- Label: authored diagnostic
- Evidence: AMENDMENT-2.md, PROTOCOL.md
- Display values: none
