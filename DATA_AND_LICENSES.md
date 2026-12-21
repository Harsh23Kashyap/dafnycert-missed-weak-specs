# Data and licences

## Data used

| Data | Source | Licence | Where it lives |
|---|---|---|---|
| DafnyCert artifact `429.zip` (2,520,612,435 bytes, md5 7189d90b8f6323ec4f040b743b2645a4): image layers, shipped runs, E1 weak-mode records, 4,401 certificates, expected_output/, SHA256SUMS | Zenodo 10.5281/zenodo.23326759 | MIT | Shared cache folder outside the package; not redistributed |
| Paper, arXiv:2611.15548v1 | arXiv | arXiv default licence, no open licence stated | Not redistributed; cited in SOURCES.md |
| Dafny 4.11.0 arm64 macOS build | github.com/dafny-lang/dafny release v4.11.0 | MIT | Shared cache folder; sha256 in environment/README.md |

## Derived data in this package

- `results/`: counts, estimates, intervals and receipts computed from the artifact. Released under MIT with our code.
- `website/public/data.json`: the per-method operator tally projected from `results/` for the estimator bench.

## Licences of code and assets

- Our code: MIT (`LICENSE`).
- taste-skill 2.5.1 files in `website/public/vendor/taste/`: MIT.
- Lucide icons: ISC.
- Epilogue and Spectral fonts in `website/public/fonts/`: SIL Open Font License 1.1, licence texts beside the fonts.
- unslop review method: CC BY 4.0, credited in THIRD_PARTY_NOTICES.md.

No personal data, no human subjects and no paid service were used.
