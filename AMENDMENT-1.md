# AMENDMENT-1 (9 Dec 2026, execution stage)

Sealed files are unchanged; `results/freeze.json` still verifies. This amendment records three facts found at the execution stage and the fixes made outside the sealed set. None of them changes the extension's data, cohort, estimators, seeds, endpoint or scoring.

## 1. The first extension attempt never started

- `results/extension/receipts/primary-1.queued_at` says 2026-12-09T02:12:22+0530. Its console log is empty and no `results/extension/primary-1/` directory was created: the job was still waiting on the heavy lock when the 9 Dec stop (disk and swap full) ended the session.
- Since no run directory and no output exist, the run name `primary-1` is unused and the sealed command is run unchanged under that name.
- Attempt 2 (queued 07:20:51) waited on the heavy lock's swap check (swap over 3 GB) and then exited 143 at 07:58:32: the waiting `prt heavy` process received SIGTERM from outside this stage, along with most other waiting jobs on the laptop (29 waiting heavy processes before, 2 after). The sealed runner never started and created no run directory. Log: `results/extension/receipts/primary-1.attempt2.console.log`.
- Attempt 3 (queued 07:58:50) ran the sealed command unchanged: exit 0 in 13.7 s, receipt `results/extension/receipts/primary-1.json.gz`, outputs in `results/extension/primary-1/`.

## 2. The certificate validator lacked its Python dependencies

- The development-slice recheck queued at 02:05 exited 1 (`results/dev/recheck_ds/validator.log`): `ModuleNotFoundError: No module named 'psutil'`, raised when the artifact's `scripts/validate_spec_certificate.py` imports `src/strategy_runner.py`. The sealed analysis environment (`environment/pyproject.toml`) holds only numpy, scipy, pandas and pytest; it was never meant to carry the artifact's own dependencies, and `scripts/validator_env.sh` pointed at it by mistake.
- Fix: a separate environment `environment/validator-a1/` (pyproject.toml and uv.lock) pinned to the artifact's own `requirements-dev.txt` (pytest 9.1.1, hypothesis 6.167.1, tqdm 4.70.0, psutil 7.2.2, PyYAML 6.0.3, matplotlib 3.11.1, numpy 2.5.2, pulp 3.3.2) on Python 3.12, and `scripts/validator_env_a1.sh`, a copy of the sealed wrapper that differs only in the interpreter path. `validator_env_a1.sh --help` prints the validator's usage, so the import chain now loads.
- The recheck is part of the baseline, not of the extension. Its commands with the amended wrapper:
  - Development slice: `cd ../../toolkit && python3 -m prt heavy -- ./scripts/validator_env_a1.sh dataset/spec_certificates/dafny_synthesis__RQ1-GPT4 dataset/spec_certificates/dafny_synthesis__RQ2-GPT4 dataset/spec_certificates/dafny_synthesis__RQ3-GPT4 dataset/spec_certificates/dafny_synthesis__RQ3-PaLM2 --concurrency 12`
  - `scripts/run_baseline.py` (sealed) calls `validator_env.sh`; a full-corpus recheck therefore needs an amended baseline runner or the validator called directly on every folder under `dataset/spec_certificates/`. Until that runs, the recheck stays unrun.

## 3. Wording in the sealed Question section

The sealed PROTOCOL.md Question section names the applicant by first name. Public files that quote or render the question (FINDINGS.md, the website) describe it as the study's question of how to measure what a checker misses without the correct answers, with no personal name. The sealed file itself stays as written.
