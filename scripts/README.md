# scripts

- `fetch_artifact.py`: parallel ranged download of the Zenodo archive with an MD5 check. `follow_parts.py` streams bytes of a partial download.
- `extract_image.py`: unpacks the needed paths from the artifact's image layers with tar, without Docker.
- `run_baseline.py <run-name> [--skip-recheck]`: Table 5 re-score into results/baseline/<run-name>/. The certificate recheck part calls `validator_env.sh`, which lacks psutil; AMENDMENT-1.md adds `validator_env_a1.sh`.
- `run_extension.py <run-name>`: the capture-recapture run into results/extension/<run-name>/, refusing to overwrite.
- `run_amendment2.py <run-name>`: the AMENDMENT-2 operator-set sweep (all 4,194,304 supersets of the deployed 12, 100,000 random 12-operator draws) into results/extension/<run-name>/, refusing to overwrite. It checks its own seal, results/freeze-amendment-2.json. About 10 s.
- `recheck_certificates.py`: portable launcher for the optional native certificate recheck. Resolves paths before changing directories, preserves the validator virtual environment, and reports missing files before execution. `--check` checks paths only. See `environment/NATIVE_RECHECK.md`. This operational addition is not a sealed scientific runner.
- `with_receipt.py`: runs a command and keeps a gzip receipt.

The sealed research runners check the seal before they start. The artifact must be in the shared cache folder (see environment/README.md).
