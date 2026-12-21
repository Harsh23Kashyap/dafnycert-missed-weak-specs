# FEASIBILITY

Checked on 9 Dec 2026 on an Apple M4 Pro (14 cores, 48 GB), macOS, no Docker.

## Tools and versions

| Tool | Version | Source | sha256 |
|---|---|---|---|
| Python (uv) | 3.12.13 | uv-managed CPython | pinned by `environment/uv.lock` |
| numpy, scipy, pandas, pytest | 2.3.5, 1.16.3, 2.3.3, 8.4.2 | PyPI via uv | `environment/uv.lock` |
| Dafny | 4.11.0+fcb2042d6d043a2634f0854338c08feeaaaf4ae2 | https://github.com/dafny-lang/dafny/releases/download/v4.11.0/dafny-4.11.0-arm64-macos-13.zip | c90c75e7d5db9c6ccbb7127840dfe43f0ac938b039a7ebed146d8ead383a572f |
| Z3 (bundled with Dafny) | 4.12.1 and 4.14.1 | same zip | inside the zip |
| .NET SDK | 8.0.425 (the image pins the same SDK) | https://builds.dotnet.microsoft.com/dotnet/Sdk/8.0.425/dotnet-sdk-8.0.425-osx-arm64.tar.gz | 6a2c4216473bd152497ee2bb074ba8bb8919e1ea4d87270e062ac6aee5991571 |
| curl, tar | system | macOS | n/a |

## Install commands used

```bash
cd environment && uv lock && uv sync
mkdir -p cache/src/dafny-4.11.0 && cd cache/src/dafny-4.11.0
curl -sL -m 600 -o dafny-4.11.0-arm64-macos-13.zip https://github.com/dafny-lang/dafny/releases/download/v4.11.0/dafny-4.11.0-arm64-macos-13.zip
unzip -q -o dafny-4.11.0-arm64-macos-13.zip
mkdir -p z3path && ln -sf ../dafny/z3/bin/z3-4.12.1 z3path/z3     # the AST helper looks for `z3` on PATH
mkdir -p cache/src/dotnet-sdk-8.0.425/sdk && cd cache/src/dotnet-sdk-8.0.425
curl -sL -o dotnet-sdk-8.0.425-osx-arm64.tar.gz https://builds.dotnet.microsoft.com/dotnet/Sdk/8.0.425/dotnet-sdk-8.0.425-osx-arm64.tar.gz
tar xzf dotnet-sdk-8.0.425-osx-arm64.tar.gz -C sdk
python3 scripts/follow_parts.py <cache>/429.zip.parts 149 2518377201 | python3 scripts/extract_image.py - <cache>/image
```

## Pinned inputs

| Input | Where | Size | Checksum |
|---|---|---|---|
| Zenodo 10.5281/zenodo.23326759, 429.zip | cache/datasets/zenodo-23326759-dafnycert/ | 2,520,612,435 bytes | md5 7189d90b8f6323ec4f040b743b2645a4 (Zenodo record) |
| 429/dafnycert-artifact.tar.gz (stored, method 0, at zip offset 149) | streamed, not kept | 2,518,377,201 bytes | sha256 bf091e67997a2e01b4d4f905a2f2c3d80a0b55af41aea960510f4ac5d349ab7b (artifact SHA256SUMS) |
| 477 small files of 429.zip | cache/datasets/zenodo-23326759-dafnycert/unzipped-small/ | | all match SHA256SUMS (checked in stages 1 to 3) |
| Paper | private/paper/dafnycert-2611.15548v1.pdf | 25 pages | sha256 b22cac7a4fa1e90210b9eb361c5e7536ea89c24312be3908b0960008b23d9077 |

## Preflight

- Dafny 4.11.0 on arm64: `dafny verify` on a two-method test file prints "2 verified, 0 errors"; `dafny run --target py` prints the expected output; `dafny run` with the default C# target fails because no .NET SDK is installed ("Unable to start dotnet").
- Unit tests: `environment/.venv/bin/python -m pytest -q tests` gives 17 passed (estimators, scorer, image extractor, runner seal and overwrite refusals).
- Download: one Zenodo connection ran at about 7 KB/s and 64 MB ranges at about 50 KB/s each kept hitting curl's 900 s cap and restarting. `scripts/fetch_artifact.py` now keeps partial bytes and fetches 4 MB pieces over 16 connections; `scripts/follow_parts.py` pipes the stored image bytes to `scripts/extract_image.py` while the download runs, so unpacking overlaps the transfer. Both are network and disk bound, not CPU bound, so they run outside `prt heavy` (holding the shared heavy lock through a 40 minute download would block other packages).

## Preflight log

- 01:31 to 01:55: image streamed and unpacked; extract.log ends `input bytes 2518377201 sha256 bf091e67997a2e01b4d4f905a2f2c3d80a0b55af41aea960510f4ac5d349ab7b`, equal to the artifact's SHA256SUMS. The unpacked /workspace is 1.8 GB (results 863 MB, external 737 MB, dataset 105 MB, .cache 49 MB). The 429.zip parts were deleted after this check instead of being joined, to keep 2.5 GB of disk (free space was 15 GB); the zip MD5 was therefore not computed, and the image sha256 stands in for it.
- The OCI image has one layer holding /workspace (21,230 entries under workspace/).
- Native validator: `scripts/validator_env.sh` runs `scripts/validate_spec_certificate.py` from the image with Dafny 4.11.0, Z3 4.12.1 as `z3`, and .NET 8.0.425 for `dafny run` (C# target) and the prebuilt AST helper `tools/dafny_ast_info` (a portable net8.0 DLL that runs on arm64). The three README example certificates: 3 of 3 PASS.
- Setting differences from the paper's container: Dafny 4.11.0 instead of 4.11.1, macOS arm64 instead of Linux x86-64, the uv Python 3.12.13 instead of 3.12.3. The validator ran in the uv environment above with no extra packages installed.
- `prt heavy` queue: at 02:05 more than ten jobs from other packages were waiting; the dev-slice recheck is queued there. The 3.5 s power simulation and the seconds-long scorer runs did not go through the lock (well under the few-minutes threshold).
