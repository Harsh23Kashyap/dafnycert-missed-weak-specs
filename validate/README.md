# validate

- `validate_extension.py <record.json> <out.json>`: a second implementation that imports nothing from src/ or scripts/. It recomputes every count, estimator, interval and outcome from the raw E1 records, runs its own file-cluster bootstrap and tests itself on planted corruptions. Needs the artifact. Output on the primary run: results/extension-validation.json.
- `compare_rerun.py <orig-dir> <rerun-dir> <out.json> <command ...>`: compares two run folders field by field. Needs only the saved results:

```bash
python3 -B validate/compare_rerun.py results/extension/primary-1 results/extension/primary-rerun-1 "$(mktemp -d)/rerun.json" check
```

Expected: `{"matched": true, "n_compared": 309, "n_differences": 0}`.

Added in the fix round (12 Dec), each a second implementation that imports nothing from src/, scripts/ or the other validators:

- `validate_amendment2.py <amendment2.json> <out.json>`: rebuilds the 491 x 34 detection matrix from the raw E1 JSON and the certificate names, recomputes all 4,194,304 Part A supersets by bitmask, replays the 100,000 Part B draws, checks the Part B share against 100,000 draws from a separate stream (tolerance 0.01), checks both seals, and runs 12 planted corruptions. Outputs: results/amendment-2-validation.json, results/amendment-2-rerun-validation.json. About 25 s.
- `validate_table5.py <table5.json> <out.json>`: recomputes the Table 5 counts and MCCs from the three shipped run files and the certificate names in the 7 corpus folders, with 8 planted corruptions. Outputs: results/table5-validation.json, results/table5-rerun-validation.json.
- `compare_reruns.py <out rerun.json> <environment> <commands ...>`: exact field comparison of three original and clean-rerun pairs (primary extension, AMENDMENT-2, Table 5 re-score). Output: results/rerun.json (3,304 fields, 0 differences). The 9 Dec rerun record is kept at results/rerun.primary-1.json.
