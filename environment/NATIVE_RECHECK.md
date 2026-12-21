# Optional native certificate recheck

The 4,401-certificate and Dafny-Synthesis rechecks remain unrun. The historical wrappers are retained for provenance. In the public copy, their redacted relative paths become incorrect after switching into the artifact workspace. The sealed baseline still calls its historical wrapper; this launcher does not change that runner or any saved result.

`scripts/recheck_certificates.py` is an operational addition made after the study. It launches the artifact's own `scripts/validate_spec_certificate.py` with absolute tool paths and the AMENDMENT-1 validator environment. It does not copy, change or replace the artifact validator.

## Inputs

- The exact unpacked DafnyCert artifact workspace, containing its validator, corpora and certificates.
- The toolchain layout recorded by the study: `dafny-4.11.0/dafny/dafny`, `dafny-4.11.0/z3path/z3` pointing to bundled Z3 4.12.1, and `dotnet-sdk-8.0.425/sdk/dotnet` below a toolchain directory.
- The validator environment at `environment/validator-a1/.venv/`, created from its existing lock with `uv sync --frozen`. This is separate from the analysis environment.

The launcher defaults to the package's validator environment and a shared `cache/` two directory levels above the package. A standalone clone can pass explicit paths. All overrides should be recorded with any resulting certificate report.

## Check paths

From the repository root, replace the two absolute paths with the local artifact and toolchain directories:

```bash
python3 scripts/recheck_certificates.py \
  --workspace /absolute/path/to/artifact/workspace \
  --tools /absolute/path/to/cache/src \
  --python "$PWD/environment/validator-a1/.venv/bin/python" \
  --check
```

This checks file presence and executable permissions only. It does not verify dependency versions, input hashes or certificate validity. Verify the original artifact and toolchain hashes and versions separately before a research recheck. Python's virtual-environment executable path is retained rather than resolving its symlink to the base interpreter.

## Execute when the exact inputs are available

Use the same path options, remove `--check`, then append:

```text
-- dataset/spec_certificates --concurrency 12
```

Arguments after `--` go unchanged to the artifact validator. The process runs inside the artifact workspace with the recorded Dafny, Z3 and .NET directories on PATH and a clean environment. This may write validator outputs in that workspace; retain its first attempt and logs. This launcher does not create the study's receipt or validate the original seal for you. Use the existing receipt helper and check the original seals separately when recording a research recheck.

Five fixture tests exercise path resolution, spaces, arguments, virtual-environment preservation and missing inputs. Their success is not evidence of a native Dafny run.
