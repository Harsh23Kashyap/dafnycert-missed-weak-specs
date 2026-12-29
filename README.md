# What a weakness search misses in DafnyCert

[Open the website](https://harsh-specification-checks.dhruv249983.chatgpt.site) · [Browse the source](https://github.com/Harsh23Kashyap/dafnycert-missed-weak-specs)

**Project guide:** [Results and limitations](FINDINGS.md) · [Study plan](PROTOCOL.md) · [Website setup](website/README.md) · [Release notes](SOURCE_RELEASE_NOTES.md)

An independent study of Silva, Amaral, Martins and Mendes, "DafnyCert: Certifying Specification Strength in Dafny" (arXiv:2611.15548v1, November 2026), built on the paper's released artifact (Zenodo 10.5281/zenodo.23326759, MIT licence).

## Question

DafnyCert searches for a witness that a Dafny specification is weak by mutating it with mutation operators (the E1 search). When the search finds no witness for a weak specification, that weakness goes unreported. From the search's own per-operator records, without the finished certificates, can one estimate how many weak specifications it missed?

## Finding

- On the 491-method Selection Set (298 source files), 431 methods are certified weak. The E1 search finds a witness for 404 of them and for 0 methods certified strong, so it misses 27.
- The estimate depends on which operators count as capture occasions. The same 404 detections give a Chao2 estimate of 6.9 unseen weak specifications with all 34 operators that produced a mutant (nominal 95% log-normal interval 1.9 to 25.5; file-cluster bootstrap 1.3 to 23.7, 10,000 resamples over 5 resampling streams) and 26.9 with the 12 operators the tool deploys (nominal 95% 12.0 to 60.2).
- Under the locally hash-sealed protocol, the 34-operator primary endpoint is outcome O2 (interval below 27). Scored with the same rubric, the 12-operator secondary measure is O1 (interval contains 27, width 48.3 within the limit of 54), and the protocol says O1 refutes the hypothesis. The two sealed measurements disagree, so the hypothesis is not settled here.
- AMENDMENT-2, hash-sealed before it ran: across all 4,194,304 operator sets that contain the deployed 12 (each keeps all 404 detections), Chao2 ranges from 3.5 to 37.2 (median 10.0), and the interval contains 27 in 63.6% of the sets, falling from 100% at 12 operators to 0% at 34. Of 100,000 random sets of 12 operators, none keeps all 404 detections, and the interval contains the set's own missed count in 30.9% (Wilson 95% 30.6% to 31.2%). So the near hit at the deployed 12 comes from that chosen set, not from using 12 occasions.
- Control, at 34 operators: reporting no estimate (the tool's output today) has an absolute error of 27. Chao2 has error 20.1, iChao2 18.2, the first-order jackknife (the control named in the protocol) 14.4 and the second-order jackknife 11.3. The first-order jackknife beats Chao2 by 5.7, outside the sealed tie margin of 3 methods.
- Of the 27 missed methods, 10 are in class (a): an E1 record exists, the input search found an admissible input and a mutant stayed alive. This is an operational state of one search run, not a measured capture probability.
- On Dafny-Synthesis (218 methods, used for development before the seal), 50 of 51 weak methods are detected and 1 is missed. Chao2 is 0 with interval 0 to 0, which excludes the one real miss.

## What was reproduced, extended and built

- Reproduced (released-output replay): a scorer written from the paper's definitions re-scored the shipped DafnyCert, VEB-Check and ProofPulse runs on 3,910 methods (3,323 certified weak). All 30 reported Table 5 counts match exactly, and MCC over all methods matches to 4 decimals (0.9004, 0.6569, 0.4881). DafnyCert certifies 3,570 of 3,910 methods (91.3%), as reported. With the artifact's clean-subset filter (methods with an error record in the `dafnycert_strong` run are dropped, 8 of them), the clean subset is 3,570 and clean MCC matches to 4 decimals (0.9226, 0.8837, 0.5228). The artifact's own `paper_replication/rq1_matrix.py`, run natively, gives the same values.
- Extended and measured: the capture-recapture estimate and the AMENDMENT-2 operator-set sweep above. Second implementations, which import nothing from the study code, check the primary run (126 of 126 checks), AMENDMENT-2 (34 of 34, rebuilding the 491 by 34 matrix from the raw E1 JSON) and the Table 5 re-score (49 of 49), each rejecting every planted corruption. A clean rerun from a fresh environment compared 3,304 fields across the three runners with 0 differences.
- Built: a one-page site with an estimator bench. The bench rebuilds the operator tally from the shipped per-method records for any operator set you choose, recomputes the estimate in the browser, compares two operator sets side by side and exports the result with its provenance.

## Install and run

Python 3.12 with uv, on Apple silicon macOS. No Docker, account or API key. Full setup, including Dafny 4.11.0 and the artifact download, is in `environment/README.md`.

```bash
cd environment && uv sync --frozen && cd ..
PYTHONPATH=vendor environment/.venv/bin/python -B -m pytest -q -p no:cacheprovider tests         # 22 tests (17 original, 5 launcher checks)
PYTHONPATH=vendor environment/.venv/bin/python scripts/run_baseline.py <run-name> --skip-recheck   # Table 5 re-score (needs the artifact)
PYTHONPATH=vendor environment/.venv/bin/python scripts/run_extension.py <run-name>                 # capture-recapture run (needs the artifact)
PYTHONPATH=vendor environment/.venv/bin/python scripts/run_amendment2.py <run-name>                # AMENDMENT-2 operator-set sweep (needs the artifact)
PYTHONPATH=vendor environment/.venv/bin/python validate/validate_extension.py results/extension/primary-1/extension.json "$(mktemp -d)/validation.json"
PYTHONPATH=vendor environment/.venv/bin/python validate/validate_amendment2.py results/extension/amendment-2-1/amendment2.json "$(mktemp -d)/validation.json"
PYTHONPATH=vendor environment/.venv/bin/python validate/validate_table5.py results/baseline/full-1/table5.json "$(mktemp -d)/validation.json"
python3 -B validate/compare_reruns.py "$(mktemp -d)/rerun.json" check check   # saved results only: 3,304 fields, 0 differences
```

The sealed `run_baseline.py` still uses the original three-system clean-subset rule. It reproduces 3,578 methods and a ProofPulse clean MCC of 0.5230, including the two recorded differences from the paper in `results/baseline/full-1/table5.json`. The corrected 3,570-method subset and clean MCC of 0.5228 come from the separate artifact cross-check in `results/baseline/paper-replication-crosscheck/clean_subset_check.json`, after dropping eight methods with error records in the fourth, `dafnycert_strong`, run. That correction does not rewrite the sealed runner or its first results. The 3,304-field rerun comparison checks agreement between the saved runs; it preserves those baseline differences rather than applying the later filter.

The artifact is 2.52 GB and stays outside this folder, in a shared `cache/` folder beside the project. For the optional native certificate recheck, use the portable launcher in `environment/NATIVE_RECHECK.md`. It leaves the sealed historical wrappers unchanged. The recheck is still unrun.

Site:

```bash
cd website
npm ci
npm run build      # writes website/dist/
npm run check      # data projection check
npm run preview    # serves on 127.0.0.1
```

## Evidence labels

Each claim in `CLAIMS.md` and `claims.json` carries one label: `released-output replay` (re-scoring shipped outputs), `clean rerun` (reproduced from a fresh environment), `separately implemented local validation`, `authored diagnostic` or `unrun`.

## Limits

- All intervals are nominal and conditional on the chosen operator set and on the capture model. The file-cluster bootstrap does not carry dependence between operators, and no interval carries uncertainty over which operators count as occasions. The bootstrap streams resample one fixed E1 search; they are not fresh search runs.
- Capture-recapture assumes a closed population and independent occasions. Mutation operators share inputs and code locations, so the occasions are dependent. In the development-slice simulation (`src/power_sim.py`, 300 replicates per setting), heterogeneity alone put the Chao2 interval below the truth in 13% to 36% of replicates.
- One primary cohort: 491 methods in 298 files, 27 missed. The result covers this checker on these benchmarks only.
- The witness search was not rerun. Its shipped records are taken as data.
- Unrun: the held-out Transfer Set test (AMENDMENT-2 Part C), because 2,922 of 3,355 shipped 12-operator records stop at the first confirmed witness; the recheck of all 4,401 shipped certificates with the artifact's validator; the Dafny-Synthesis certificate recheck.
- Dafny 4.11.0 for arm64 replaces the paper's 4.11.1 build, which matters only for the certificate recheck.

## Licences and credits

Our code is MIT (`LICENSE`). The DafnyCert artifact is MIT. The site uses taste-skill 2.5.1 (MIT), Lucide icons (ISC), the Epilogue and Spectral fonts (SIL OFL 1.1) and follows unslop (CC BY 4.0). Details: `THIRD_PARTY_NOTICES.md` and `DATA_AND_LICENSES.md`.

An independent study of DafnyCert: Certifying Specification Strength in Dafny; not affiliated with or endorsed by its authors.

## Running the scripts from this repository

The scripts import one helper module, prt.integrity (file hashes and run receipts), which is included in vendor/prt/. Run them from the repository root with PYTHONPATH=vendor, for example `PYTHONPATH=vendor python3 -B scripts/<script>.py`. Where a command above sets PYTHONPATH=../../toolkit, use PYTHONPATH=vendor instead.


Deployment must package the source downloads after the Vite build, which cleans the output folder. See `website/DEPLOYMENT.md` for the command. The generated archive includes the current tracked source and saved evidence, without installed environments or private working notes.
