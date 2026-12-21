# Environment

Set up on a fresh Apple silicon Mac (macOS 15 or later). No Docker, no account, no API key.

## 1. Python

```bash
cd environment
uv sync --frozen          # Python 3.12, numpy 2.3.5, scipy 1.16.3, pandas 2.3.3, pytest 8.4.2 from uv.lock
```

The virtual environment lands in `environment/.venv/` and is not part of the package; `uv.lock` pins it.

## 2. Dafny

Stable Dafny 4.11.0 for arm64 macOS, a self-contained build that bundles Z3 4.12.1 (the paper's Z3) and Z3 4.14.1:

```bash
mkdir -p ../../cache/src/dafny-4.11.0 && cd ../../cache/src/dafny-4.11.0
curl -sL -o dafny-4.11.0-arm64-macos-13.zip \
  https://github.com/dafny-lang/dafny/releases/download/v4.11.0/dafny-4.11.0-arm64-macos-13.zip
shasum -a 256 dafny-4.11.0-arm64-macos-13.zip   # c90c75e7d5db9c6ccbb7127840dfe43f0ac938b039a7ebed146d8ead383a572f
unzip -q dafny-4.11.0-arm64-macos-13.zip
dafny/dafny --version                            # 4.11.0+fcb2042d6d043a2634f0854338c08feeaaaf4ae2
```

A file fetched with curl carries no quarantine flag, so the bundled `allow_on_mac.sh` is not needed and is not run. The paper's image uses Dafny 4.11.1, which has no stable release; see FEASIBILITY.md for how the difference is handled.

## 3. Artifact

The Zenodo record 10.5281/zenodo.23326759 (MIT) holds `429.zip` (2,520,612,435 bytes, md5 7189d90b8f6323ec4f040b743b2645a4). Download it into the shared cache with parallel resumable byte ranges:

```bash
python3 scripts/fetch_artifact.py ../../cache/datasets/zenodo-23326759-dafnycert --workers 16
```

Then extract only what the analysis reads; see `scripts/extract_image.py` and FEASIBILITY.md for the layer and path list and the sha256 of every input.

## 4. Tests

```bash
cd ..   # package root
PYTHONPATH=vendor environment/.venv/bin/python -m pytest -q tests
```
