# Sources

All accessed 2026-12-09.

## Paper studied

- Álvaro Silva, Isabel Amaral, Ruben Martins, Alexandra Mendes. "DafnyCert: Certifying Specification Strength in Dafny". arXiv 2611.15548v1, 11 Nov 2026. https://arxiv.org/abs/2611.15548
  - PDF https://arxiv.org/pdf/2611.15548v1, 25 pages, sha256 b22cac7a4fa1e90210b9eb361c5e7536ea89c24312be3908b0960008b23d9077.
  - LaTeX source https://arxiv.org/src/2611.15548v1 (main.tex, numbers.tex, tables/, figures/), sha256 a2558cc32a8879ff6d78599f39e2e4dffdb2014df33a1de6f7ecb1bc9ffa76c6.
  - License: arXiv default (no open license stated); kept in private/ and quoted only briefly.
  - Used for: the method, the evaluation, every reported number (numbers.tex holds them as macros) and the limitations.

## Artifact

- DafnyCert artifact, Zenodo record 23326759, doi 10.5281/zenodo.23326759, published 2026-10-12. https://zenodo.org/records/23326759
  - License: MIT (record metadata and LICENSE file, "Copyright (c) 2026 The authors").
  - Files: 429.zip (2,520,612,435 bytes, md5 7189d90b8f6323ec4f040b743b2645a4), README.md (24,174 bytes, md5 6db40bf9f45301f4590f55ad25ab0b06), README.pdf, LICENSE.
  - Inside 429.zip: dafnycert-artifact.tar.gz (x86-64 Docker image, sha256 bf091e67997a2e01b4d4f905a2f2c3d80a0b55af41aea960510f4ac5d349ab7b per SHA256SUMS), expected_output/, supplementary_material/, agent_prompts/, SHA256SUMS. The 477 small files were read out of the zip's tail by HTTP range request; all 477 match SHA256SUMS.
  - Stored under the shared cache (cache/datasets/zenodo-23326759-dafnycert/), not in this package.
  - Used for: the expected Table 5 values (expected_output/tables.txt), the reviewer guide's commands and claims, and (next stages) the shipped verdicts, certificates and run records.

## Source corpora inside the artifact

- Dafny-Synthesis (Misu, Lopes, Ma, Noble, "Towards AI-Assisted Synthesis of Verified Dafny Methods", FSE 2024, arXiv 2402.00247). https://github.com/Mondego/dafny-synthesis, LICENSE file GPL-3.0. Used for: dataset provenance only.
- VeriEquivBench (Zeng et al., ICLR 2026). https://github.com/PunyGoood/VeriEquivBench (cited in the paper); no LICENSE file found at the repository root on main or master. Used for: dataset provenance only. Corpus files are not copied into public files.

## Toolchain references (for the next stages)

- Dafny releases: https://github.com/dafny-lang/dafny/releases (latest stable v4.11.0, with dafny-4.11.0-arm64-macos-13.zip; no v4.11.1 tag). NuGet package index https://api.nuget.org/v3-flatcontainer/dafny/index.json (stable versions end at 4.11.0; 4.11.1 appears only as nightly builds). License: MIT.
- Z3 4.12.1: https://github.com/Z3Prover/z3/releases/tag/z3-4.12.1 (z3-4.12.1-arm64-osx-11.0.zip available). License: MIT.

## Other candidate papers (SELECTION.md)

- Yu and Martins, "Diversifying to Verify", arXiv 2607.09366v1; https://github.com/forge-lab/Diversify2Verify (MIT).
- Silva, Martins, Mendes, "ProofPulse", arXiv 2608.30818v1; https://github.com/VeriFixer/ProofPulse (MIT); Zenodo 10.5281/zenodo.21174686 (MIT).
- Silva, Mendes, Martins, "DAISY", arXiv 2511.00125v2; https://github.com/VeriFixer/daisy (MIT).
- Yang, Kolak, Hellendoorn, Martins, Le Goues, "Revisiting Unnaturalness for Automated Program Repair in the Era of Large Language Models", arXiv 2404.15236v1; https://github.com/squaresLab/entropy-apr-replication (MIT); Zenodo 10851256 (CC-BY-4.0).
- Yang, Martins, Le Goues, Hellendoorn, "Large Language Models for Test-Free Fault Localization", arXiv 2310.01726v1; https://github.com/squaresLab/LLMAO (no LICENSE file).
- Orvalho, Manquinho, Martins, "UpMax: User Partitioning for MaxSAT", arXiv 2305.16191v1; https://github.com/forge-lab/upmax (MiniSat and Open-WBO notices).
- Takashima, Cho, Martins, Jia, Pasareanu, "Crabtree", OOPSLA 2024, doi 10.1145/3689733; Zenodo 13626235 (CC-BY-4.0).

## Official pages

- Ruben Martins, personal page (last updated July 28, 2026): https://sat-group.github.io/ruben/. Used for: title, publication list, teaching history, research statement.
- CSD directory page: https://csd.cmu.edu/people/faculty/ruben-martins. Used for: department, office, courses listed for Fall 2026 and Spring 2027.
- 15-414/614 course pages: https://www.cs.cmu.edu/~15414/ and https://csd.cmu.edu/course/15614/f26. Used for: the course title and its Fall 2026 instructor.
