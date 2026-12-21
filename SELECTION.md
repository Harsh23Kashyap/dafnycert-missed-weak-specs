# Paper selection: Ruben Martins (Carnegie Mellon University)

Checked 2026-12-09. Candidates are 2023 or later papers on which Ruben Martins is an author with a Carnegie Mellon affiliation printed on the paper. Licenses were read from the LICENSE file or the Zenodo record, not from a README.

Feasibility gate: authorship verified; open access; artifact reachable; data reachable with a license; compute fits a CPU-only Apple laptop (M4 Pro, 14 cores, 48 GB) with free tools and no Docker; and the effect still shows at the scale that fits. Substance scores: scientific value (30), centrality to his current work (25), headroom for a new result (20), scale invariance (15), application and fit (10).

## Candidates

### 1. DafnyCert: Certifying Specification Strength in Dafny (2026)

- Venue: arXiv preprint 2611.15548v1, 11 Nov 2026 (cs.SE). https://arxiv.org/abs/2611.15548
- Authors: Álvaro Silva, Isabel Amaral, Ruben Martins, Alexandra Mendes. Martins is 3 of 4, affiliation "Carnegie Mellon University, Computer Science Department, Pittsburgh" in the author block; the other three are at Faculdade de Engenharia, Universidade do Porto.
- Code and data: Zenodo 10.5281/zenodo.23326759, record license MIT, LICENSE file is MIT ("Copyright (c) 2026 The authors"). The record's creator field reads "Anonymous"; the paper's Data-Availability Statement cites this record URL, which ties it to the paper. Files: 429.zip (2,520,612,435 bytes) with an x86-64 Docker image, expected_output/, supplementary material and SHA256SUMS; README.md and LICENSE outside the zip.
- Source corpora inside the artifact: Dafny-Synthesis (github.com/Mondego/dafny-synthesis, LICENSE file GPL-3.0) and VeriEquivBench (github.com/PunyGoood/VeriEquivBench, no LICENSE file found at the repository root on main or master). Corpus files stay out of public files; public files carry only counts and identifiers.
- Gate: authorship pass; access pass; artifact pass (MIT, Zenodo); data pass for re-scoring the shipped verdicts, with the corpus license caveat above; compute pass with a condition. Re-scoring the shipped verdicts is plain Python over JSON. Rechecking the 4,401 certificates needs Dafny and Z3; the image uses Dafny 4.11.1, which is not a GitHub release (the latest stable releases on GitHub and NuGet are 4.11.0, with an arm64 macOS build), and Z3 4.12.1 has an arm64 macOS release. The README times the recheck at about 36 minutes on 12 cores. Scale pass: the headline numbers are counts over released outputs, so no scale reduction is needed.
- Scores: value 26, centrality 23, headroom 18, scale invariance 14, fit 9. Total 90.
- Why: the artifact ships every verdict and every certificate, and its README says the all-operator runs of the operator-selection experiment are included, so a headline number can be re-scored exactly and a new analysis can run on the same records.

### 2. Diversifying to Verify: When Task-Equivalent Programs Differ in Verifiability (2026)

- Venue: VERIFAI Workshop 2026 (per his publication list); arXiv 2607.09366v1, 10 Jul 2026. https://arxiv.org/abs/2607.09366
- Authors: Shirley Yu (Stanford University), Ruben Martins (Carnegie Mellon University). Martins is 2 of 2.
- Code and data: github.com/forge-lab/Diversify2Verify, LICENSE file MIT ("Copyright (c) 2026 Shirley Yu, Ruben Martins"). The repository ships the 73 tasks, the 292 implementation variants and the per-stage verification results and logs.
- Gate: authorship pass; access pass; artifact pass; data pass; compute partial. Re-scoring the released verification outcomes is plain Python, but re-verifying needs Why3 and its provers (an opam toolchain built from source), and regenerating needs GPT-5.5 and GPT-5.4 through Codex (paid). Scale pass for re-scoring (73 tasks).
- Scores: value 20, centrality 18, headroom 14, scale invariance 12, fit 8. Total 72.
- Backup paper: a within-task paired reanalysis (McNemar) of verified versus not verified across representation and implementation style fits on the released outcomes.

### 3. ProofPulse: Interactive Proof Coverage Analysis for Dafny (2026)

- Venue: ASE 2026 (per his publication list); arXiv 2608.30818v1, 31 Aug 2026. https://arxiv.org/abs/2608.30818
- Authors: Álvaro F. Silva (INESC TEC, Universidade do Porto), Ruben Martins (Carnegie Mellon University, Computer Science Department), Alexandra Mendes (INESC TEC, Universidade do Porto). Martins is 2 of 3.
- Code and data: github.com/VeriFixer/ProofPulse, LICENSE file MIT ("Copyright (c) 2025 ProofPulse"); prebuilt Docker image on Zenodo 10.5281/zenodo.21174686 (MIT, 775,783,253 bytes). Evaluated on an oracle of 252 Dafny-Synthesis programs.
- Gate: authorship pass; access pass; artifact pass; data pass; compute partial (Docker-first artifact; a native Dafny build would be needed). Scale pass.
- Scores: value 18, centrality 20, headroom 12, scale invariance 11, fit 8. Total 69.
- Note: DafnyCert already runs ProofPulse as a baseline on all 3,910 methods (MCC 0.4881), so most of what ProofPulse alone could show is inside candidate 1.

### 4. Revisiting Unnaturalness for Automated Program Repair in the Era of Large Language Models (2025)

- Venue: ICSE 2025; arXiv 2404.15236v1. https://arxiv.org/abs/2404.15236
- Authors: Aidan Z. H. Yang, Sophia Kolak, Vincent J. Hellendoorn, Ruben Martins, Claire Le Goues, all Carnegie Mellon University. Martins is 4 of 5.
- Code and data: github.com/squaresLab/entropy-apr-replication, LICENSE file MIT ("Copyright (c) 2024 squaresLab"); replication data on Zenodo 10851256 (CC-BY-4.0, 850,351,085 bytes). Defects4J subject programs keep their own licenses.
- Gate: authorship pass; access pass; artifact pass; data pass; compute partial (saved entropies re-score on CPU; recomputing entropy needs a code LLM and the README assumes CUDA). Scale partial: a smaller local model changes the entropy values the effect depends on.
- Scores: value 20, centrality 13, headroom 14, scale invariance 8, fit 6. Total 61.

### 5. DAISY: Fault-Guided Assertion Inference for Dafny (2026)

- Venue: ICTAI 2026 (per his publication list); arXiv 2511.00125v2, 11 Nov 2026. https://arxiv.org/abs/2511.00125
- Authors: Álvaro F. Silva, Alexandra Mendes (Universidade do Porto), Ruben Martins (Carnegie Mellon University, Computer Science Department). Martins is 3 of 3 on arXiv and on his list.
- Code and data: the paper says the tool is on GitHub with a Zenodo artifact but prints no URL in the extracted text; the repository github.com/VeriFixer/daisy carries an MIT LICENSE file. That repository was not tied to the paper beyond its name and organization.
- Gate: fail. The method generates assertions with paid LLM APIs (Claude, GPT and others through Amazon Bedrock and OpenAI), so the effect cannot be rerun with free tools.
- Not scored.

### 6. Large Language Models for Test-Free Fault Localization (2024)

- Venue: ICSE 2024; arXiv 2310.01726v1. https://arxiv.org/abs/2310.01726
- Authors: Aidan Z. H. Yang, Ruben Martins, Claire Le Goues, Vincent J. Hellendoorn, all Carnegie Mellon University. Martins is 2 of 4 on arXiv (3 of 4 on his publication list).
- Code: github.com/squaresLab/LLMAO. No LICENSE file on main or master.
- Gate: fail on license (unlicensed code may only be used privately and never copied into public files).
- Not scored.

### 7. UpMax: User Partitioning for MaxSAT (2023)

- Venue: SAT 2023 (LIPIcs); arXiv 2305.16191v1. https://arxiv.org/abs/2305.16191
- Authors: Pedro Orvalho, Vasco Manquinho (INESC-ID, Universidade de Lisboa), Ruben Martins (Carnegie Mellon University). Martins is 3 of 3.
- Code: github.com/forge-lab/upmax, LICENSE file with MiniSat and Open-WBO MIT-style notices. Data: MaxSAT Evaluation instances (no formal license).
- Gate: fail on design. The effect is solver run time under a budget, a wall-clock timing study that a shared laptop measures poorly, and the C++ solver is built from source.
- Not scored.

### 8. Crabtree: Rust API Test Synthesis Guided by Coverage and Type (2024)

- Venue: OOPSLA 2024 (PACMPL), doi 10.1145/3689733.
- Authors (his publication list): Yoshiki Takashima, Chanhee Cho, Ruben Martins, Limin Jia, Corina Pasareanu. Martins is 3 of 5. The ACM page blocks scripted access, so the printed affiliation was not checked.
- Artifact: Zenodo 13626235 (CC-BY-4.0), one 6,398,576,640-byte tar of Docker images; the README asks for Ubuntu 22.04 x86-64, Docker and 10 CPUs for the reduced replication.
- Gate: fail (Docker and x86-64 Linux only; 100 GB storage).
- Not scored.

## Chosen paper

Chosen: DafnyCert: Certifying Specification Strength in Dafny (arXiv 2611.15548v1), candidate 1, total 90 of 100.

- Reproduction target: Table 5 (RQ1). DafnyCert TP 3,286, FP 61, TN 526, FN 37 (21 classified plus 16 unanswered) on 3,910 methods, MCC(all) 0.9004, against VEB-Check 0.6569 and ProofPulse 0.4881; 3,570 of 3,910 methods (91.3%) certified automatically. Method: independent re-scoring of the shipped verdicts against the shipped certificates, then a native recheck of the 4,401 certificates.
- Extension direction (to be fixed in the design stage): on the 491-method Selection Set, 431 specifications are certified weak and the all-operator mutation search finds a witness for 404, so 27 weak specifications are invisible to it. Treating each mutation operator as a capture occasion gives an estimate of that unseen count from the search records alone, which can then be compared with the true 27.
- Runner-up and backup: Diversifying to Verify (candidate 2), if the DafnyCert artifact cannot be unpacked or rechecked natively.
