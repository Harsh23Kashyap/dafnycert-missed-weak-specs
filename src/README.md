# src

Study code, sealed with PROTOCOL.md (hashes in results/freeze.json).

- `incidence.py`: builds the method-by-operator witness matrix from the shipped E1 weak-mode records.
- `capture.py`: Chao2 with its log-normal interval, iChao2 and the first- and second-order incidence jackknife.
- `rescore.py`, `table5.py`: the scorer for Table 5, written from the paper's definitions, and the driver over the three shipped runs.
- `power_sim.py`: the simulation run before the protocol was locally hash-sealed.

Run through `scripts/run_extension.py`, `scripts/run_amendment2.py` (which imports `capture.py` and `incidence.py`) and `scripts/run_baseline.py`. Tests: `environment/.venv/bin/python -B -m pytest -q -p no:cacheprovider tests` from the package root.

`table5.py` preserves the original three-system clean subset (3,578 methods). The later four-run error filter is recorded separately in `results/baseline/paper-replication-crosscheck/clean_subset_check.json` (3,570 methods); it is not applied by this sealed source. See the main README for the two baseline differences and the cross-check.
