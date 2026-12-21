# tests

17 original unit tests cover the estimators, the scorer, image extraction and the runners' seal and overwrite checks. Five additional tests cover the portable validator launcher's path handling, virtual environment and process arguments. All 22 use small fixtures and need no artifact; the launcher fixtures do not check any Dafny certificate.

Run from the package root: `PYTHONPATH=vendor environment/.venv/bin/python -B -m pytest -q -p no:cacheprovider tests`.
