# AMENDMENT-2 (12 Dec 2026, fix round 1, execution stage)

Sealed files are unchanged; `results/freeze.json` still verifies. This amendment adds one sensitivity analysis on the existing Selection Set matrix and records why a second planned check (the Transfer Set) cannot run. It does not change the primary cohort, the estimators, the primary endpoint or its scoring: the primary outcome of run `primary-1` stays as recorded. This file and its runner `scripts/run_amendment2.py` are hash-sealed in `results/freeze-amendment-2.json` before the runner first executes.

## Why

The sealed run gives two Chao2 estimates from the same 404 detections: 6.9 (95% 1.9 to 25.5) with all 34 operators as occasions and 26.9 (95% 12.0 to 60.2) with the 12 deployed operators. The deployed 12 were chosen in the paper as a cover that keeps all 404 detections, so the 12-operator figure may reflect that selection rather than the number of occasions. Two questions follow: how much the estimate moves with the occasion definition, and where the selected cover falls among other 12-operator sets.

## What was seen before this seal

- The sealed outputs of `primary-1` (above), including the deployed-12 counts Q1 38 and Q2 23.
- A tally of the shipped weak-mode cache (no truth labels used) to decide whether the Transfer Set check can run: of the 3,355 records on the `veribench_*` datasets with the 12-operator option, 2,922 have `stopped_reason` `witness_confirmed_early_stop`, 331 `completed`, 95 `timeout` and 7 none. Among the 2,922 early-stopped records the number of operators with a witness is 1 (1,532), 2 (1,388) or 3 (2).
- No superset or random-subset estimate was computed before the seal.

## Part A: superset sweep (exhaustive)

- Population: every operator set S with the 12 deployed operators in S and S inside the 34 operators of the E1 matrix: 2^22 = 4,194,304 sets, sizes 12 to 34. Every such S keeps all 404 detections, so M = 27 and the class (a) count is 10 for all of them (checked by the runner, not assumed).
- Per set: Q1 and Q2 on the restricted matrix, bias-corrected Chao2 unseen count with Chao's variance and log-normal 95% interval (src/capture.py formulas), the first-order jackknife, and the sealed outcome rule (O1, inconclusive, O2, O3, O4 as in PROTOCOL.md, with M = 27 and class (a) = 10).
- Reported by set size and overall: number of sets; Chao2 minimum, 2.5th, 25th, 50th, 75th, 97.5th percentile and maximum; jackknife-1 median; share of sets whose interval contains 27; outcome counts; a set-size by Chao2 histogram with bins of width 1.
- Checks inside the runner: the 12-set and the 34-set reproduce the sealed `primary-1` values exactly; 2,000 random supersets (resampling stream 20261215) recomputed through `capture.estimate_all` on the column subset agree with the vectorized sweep.

## Part B: random 12-operator subsets

- 100,000 draws of 12 operators out of 34, each without replacement, resampling stream 20261214. For each draw: detected count, its own true missed count M_S (certified weak with no detection by S), class (a) count among those M_S, Q1, Q2, Chao2 unseen count and interval, jackknife-1, and the sealed outcome rule with M_S.
- Reported: share of draws whose interval contains their own M_S, with a Wilson 95% interval for that share; outcome counts; distribution of Chao2 error (estimate minus M_S); the share of draws that keep all 404 detections and, among them, the same quantities; the deployed set's position as the share of draws at or below its value for detected count, Q1, Chao2 estimate and absolute error.

## Reading rules fixed now

- Part A: if fewer than half of the 2^22 supersets score O1, the 12-operator O1 is reported as dependent on the operator set, and the headline becomes the range of Chao2 estimates from the same 404 detections.
- Part B: if fewer than half of the random 12-operator draws have an interval that contains their own M_S, the deployed-12 result is reported as a property of the chosen cover, not of using 12 occasions.
- All intervals here are nominal log-normal intervals conditional on the occasion set; Part A and Part B are sensitivity analyses on one fixed E1 search, not new search runs, and they do not rescore H1.

## Part C: Transfer Set held-out test (not run)

The fix round planned a held-out test on the 240 Transfer Set misses (2,841 weak, 2,601 detected by the 12 operators) and on the full corpus (268), on the condition that the shipped 12-operator records keep per-operator outcomes with no early stop. They do not: 2,922 of the 3,355 `veribench_*` records stopped at the first confirmed witness, so a method's count of detecting operators is cut at 1 to 3 by the search itself. Q1 and Q2 from these records would count stopping, not capture, and Chao2 on them is not an estimate of the unseen count. E1-style records (all operators, no early stop) exist only for the Selection Set (489) and Dafny-Synthesis (217). Part C stays unrun. Running it needs a fresh all-operator weakness search with no early stop on the Transfer Set, which is a fresh search run, not a re-analysis, and is outside this stage's 45-minute time box.

## Runner

`scripts/run_amendment2.py <run_name>` checks both seals, refuses an existing run directory, and writes `results/extension/<run_name>/amendment2.json` and `progress.jsonl`. Command, through a gzip receipt:

`./environment/.venv/bin/python ./scripts/with_receipt.py ./results/extension/receipts/amendment-2-1.json.gz 1800 -- ./environment/.venv/bin/python ./scripts/run_amendment2.py amendment-2-1`

This is light numpy work on a 491 by 34 matrix, so it runs directly, not through `prt heavy`.
