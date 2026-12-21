# Exposure ledger

What of the evaluation data was seen before the seal, and by which command. Primary cohort: the Selection Set per-operator witness records of the E1 run (`results/dafnycert_weak_20260924T003435`, `.cache/dafnycert_weak/` entries for Selection Set methods). Development slice: the Dafny-Synthesis E1 run (`results/dafnycert_weak_20260924T003438`) and every Dafny-Synthesis row of the other runs.

| When (9 Dec 2026, IST, approximate) | What was opened | Exposure of the primary cohort |
|---|---|---|
| stages 1 to 3 | paper text: 431 weak, 404 with an E1 witness, 27 without (Table 6, E9 text) | aggregate totals only, as published |
| 01:27 | BASELINE_FIDELITY.md Reported, Ours, Tolerance written | none |
| 01:47 | one cache record (veribench_Easy, deployed 12-operator options) to read the schema | none |
| 01:48 | scan of all 5,309 cache records counting run option by dataset: 489 E1 (`--gather-timing-data`) records have dataset Sample | record count only; no detection data |
| 01:49 | one Dafny-Synthesis E1 record and its witness_candidate_checks, to read the schema | none (development slice) |
| 01:50 | dataset/spec_certificates/classification_overview.md: Sample 60 strong, 431 weak, 97 changed; about 16 rows of Sample label overrides (benchmark label versus certified label) | truth labels for a few methods; no E1 detection data |
| 01:51 | Dafny-Synthesis E1 incidence matrix: 34 operators, 50 of 51 weak detected, 0 strong detected, Q1 1, Q2 6, missed NegativeNumbers (class a) | development slice |
| 01:58 | power simulation with Dafny-Synthesis operator rates | development slice |
| 02:04 | Table 5 re-score on the 218 Dafny-Synthesis methods | development slice |
| 02:07 | run_extension.analyse on the Dafny-Synthesis cohort only (200 resamples per seed), smoke test | development slice |
