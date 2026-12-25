# From Constitution to Code: Evaluating Security Requirement Propagation and Compliance in AI-Assisted Spec-Driven Development

[![Release](https://img.shields.io/badge/Release-v1.1.2--pilot--complete-0f172a.svg)](VERSION)
[![Cohort](https://img.shields.io/badge/Pilot_Cohort-PILOT--36--2026--V1-0284c7.svg)](data/sap_v03_complete_results.json)
[![Standard](https://img.shields.io/badge/Standard-OWASP_ASVS_v5.0.0-0f766e.svg)](protocol/specs/asvs_applicability_matrix_v0.5.csv)
[![Blinding](https://img.shields.io/badge/Blinding-108%2F108_Run--Coders_UNKNOWN_(0_Cues)-10b981.svg)](data/tables/blinding_summary.csv)
[![License](https://img.shields.io/badge/License-MIT_%7C_CC_BY_4.0_%7C_CC_BY--SA_4.0-64748b.svg)](LICENSE)

> **Official Replication Package (`v1.1.2-pilot-complete`)**  
> **Indonesian Title:** *Dari Constitution ke Kode: Evaluasi Propagasi dan Pemenuhan Persyaratan Keamanan dalam Pengembangan Perangkat Lunak Berbasis Spesifikasi dengan Bantuan AI*  
> **Repository:** <https://github.com/azureice10/sdd-asvs>  
> **Authors:** R. Budiarto Hadiprakoso, Girinoto, Hermawan Setiawan — *Politeknik Siber dan Sandi Negara (PoltekSSN), Indonesia*

---

## Overview

This repository provides the **public-safe replication package**, prospectively specified protocol artifacts (pre-freeze draft copies), sanitized locked datasets, anonymized inter-rater coding sheets, and zero-dependency Python verification scripts for our controlled randomized complete-block pilot experiment (**`PILOT-36-2026-V1`**, $N = 36$ eligible runs across 9 blocks $\times$ 4 constitution arms; 39 total attempts with 3 pure external infrastructure replacements: 1 five-hour subscription quota limit `DEV-WP9B-01`, 1 host system restart `DEV-WP9B-02`, and 1 Windows host sleep/hibernate `DEV-WP9B-03`).

### Primary Empirical Contribution: *The Tasks Bottleneck* & *Stage-of-Entry Leakage*
We trace **768 logical propagation units** ($6\text{ C1/C2 runs per task} \times [4 + 7 + 5 = 16\text{ E anchors}] \times 8\text{ snapshots}$, i.e. 96 run–anchor pairs $\times$ 8). A **post-hoc** split into a fixed-denominator cohort (`Fixed-12E`, $N_{\text{obs}} = 72$) and a stage-of-entry cohort (`Entry-4E`, $N_{\text{obs}} = 24$ entering at `PLAN0`) describes two patterns of weakening:
1. ***The Tasks Bottleneck*:** On `Fixed-12E`, full preservation drops from **98.6% (`71/72`)** at `PLAN0` to **83.3% (`60/72`)** at `TASKS0`. All 12 weakened units come from **3 of 12 anchors** (`SEC-FILE-04`, `SEC-MASS-01`, `SEC-FILE-03`), the two raters initially disagreed on 6 of them (all six adjudicated as `W`; each rater alone gives 63/72 = 87.5%; $\alpha = 0.62$ for these units), and **all 12 recovered in code and passed final verification**. The pilot shows incomplete `tasks.md` artifacts, not reduced final security.
2. ***Stage-of-Entry Leakage*:** On `Entry-4E`, only **45.8% (`11/24`)** enter as `P` (4 `W`, 9 `O`); 12 of these 13 cases come from two diagnostic anchors. All 5 final `CODE_F = W` units belong to this cohort, and 4 of the 5 concern documentation (`SEC-AUTH-D01`).

### Execution Environment
Agent `codex-0.179.0` with model `gpt-5.6-terra`; GitHub Spec Kit commit `ef49c038`; Laravel 11.57.2, PHP 8.3.38, MariaDB 11.4.14, and Nginx in separate Docker containers; active time limit 3,600 s per run. The internal approval prompts and sandbox of the agent were disabled for unattended execution, and each run used its own Docker bridge network. The first run started on 19 December 2026. The run manifest is not included in this package.

---

## Headline Empirical Findings (`PILOT-36-2026-V1`)

| Research Dimension | Key Metric / Control | Observed Pilot Result (`N = 36`, `n = 9` blocks — descriptive) |
| :--- | :--- | :--- |
| **Integrity & Blinding** | Cryptographic locks (`RUN-P13`) & blind coding | **6/6 locks verified**; **108/108** run–coder pairs (`72` CR + `36` RQ3 across **314** package evaluations) `UNKNOWN` (0 ASVS cues); CR $\alpha = 0.848$, RQ3 all-manual $\alpha = 0.804$ (fresh first-stage $\alpha = 0.773$, below the 0.80 protocol threshold; Gwet's $\text{AC1} = 0.949$); prospective inheritance audit **16/16 (100%)** |
| **RQ1 (Effectiveness, Pilot Descriptive)** | `JSFS_primary` (`K1: C2 − A`, `K2: C2 − B`) | **+11.11 pp** Primary Option 1 (`66.7% → 77.8%`, Tango 95% `[−22.1, +43.5]`); **+22.22 pp** Sensitivity Option B (`66.7% → 88.9%`, `[−14.3, +54.7]`); **+6.67 pp** fractional 14 `E` (`88.89% → 95.56%`). Over all 16 `E` anchors joint success is 6/9, 6/9, 7/9, 6/9 (`A`, `B`, `C1`, `C2`), so `K1 = K2 = 0`; without `T02`, `K1`-`K3` are also 0. Intervals span zero at $n = 9$ blocks (descriptive pilot evidence, not confirmatory superiority). |
| **RQ1 (Control Level)** | Non-default `T02 SEC-SES-02` (`ASVS 7.2.4` re-auth rotation) | **0/6 (`A=0/3, B=0/3`) vs. 5/6 (`C1=3/3, C2=2/3`)**, on a rule that `C1/C2` state explicitly; `T01` & `T03` hit 12/12 ceiling; held-out `H` security event logging hit **0/24 floor** (no spillover) |
| **RQ2 (Rule Design)** | `K5 (B − A)`, `K3 (C1 − B)`, `K4 (C2 − C1)` | Generic `B` = **0.00 pp** over `A`; `C1 − B` = **+11.11 / +22.22 pp** binary, but **+2.22 / 0.00 pp** (14 `E`) and **−1.59 / −3.17 pp** (16 `E`) fractional, Option 1 / B; structured + IDs `C2 − C1` = **0.00 pp** binary (**+4.44 pp** fractional 14 `E`) |
| **RQ3 (Propagation)** | `Fixed-12E` (`72` pairs) vs. `Entry-4E` (`24` pairs) & `CODE_F × VERIFY_F` | **0 contradictions** in 768 logical units (720 applicable, all observable); `Fixed-12E`: `100% → 98.6% → 83.3% → 100%`; `Entry-4E`: `NA → 45.8% → 37.5% → 79.2%`. Under Option B, **93/93 (100%)** verifiable `CODE_F × VERIFY_F` concordance (convergent validity; excludes 3 `UNVERIFIED` gate units; Option 1 has 2 `T02-CR-09` discordances) |
| **RQ4 (Efficiency & Uncertainty)** | Active runtime, tokens & 95% exact stratified bootstrap CIs | **36/36** completed in 1 `CONVERGE` cycle (95.7–96.1% cache hit); `C2` shows no observed penalty (`K1 C2−A`: **−1.75 min `[−3.77, +0.25]`**, **−0.42M tokens `[−1.68M, +0.85M]`**), whereas `K3 C1−B` adds **+1.96 min `[+0.15, +4.07]`** and **+1.84M tokens `[+0.12M, +3.89M]`** |
| **Progression Gate** | 12 criteria, condensed from the 13 dimensions of `Protocol v0.6 §12` | **9 GO, 3 REVISE (`PG-06`, `PG-09`, `PG-10`)**. `PG-06` is the authors' judgment, not a missed threshold; `PG-12` rests on partial evidence (review time and cost were not recorded); the experts recorded `PG-09` as GO with diagnostic note $\rightarrow$ Expert decision: **`GO WITH TARGETED REFINEMENTS` (Option `M1`: 2 models $\times$ 12 tasks $\times$ 3 reps = 288 runs)**. The manuscript lists 3 models $\times$ 10 tasks (360 runs) as a second candidate, subject to a fuller simulation |

---

## Repository Structure

```text
sdd-asvs/
├── README.md                              # Overview, headline table, and reproducibility guide
├── VERSION                                # Release version identifier (v1.1.2-pilot-complete)
├── CHANGELOG.md                           # Revision history
├── LICENSE                                # Explicit per-artifact licensing (MIT / CC BY 4.0 / CC BY-SA 4.0)
├── CITATION.cff                           # GitHub citation metadata
├── RELEASE_MANIFEST.json                  # Machine-readable artifact inventory & SHA-256 checksums
├── SHA256SUMS.txt                         # Standard SHA-256 checksum manifest
├── protocol/
│   ├── prompts/                           # Five verbatim stage prompts and their SHA-256 hashes
│   ├── review_guides/                     # CR and RQ3 rater guides, CR checklist, RQ3 anchor sheet
│   ├── constitutions/                     # Frozen constitution variants A, B, C1, C2
│   ├── benchmarks/                        # Public task contracts (T01, T02, T03, S00)
│   └── specs/                             # Pilot protocol v0.6, Codebook v0.5, SAP v0.3, ASVS matrix v0.5, audits,
│                                          #   data dictionary, evaluator/runner/starter specs, CAL-12 note
├── evaluator/                             # Independent evaluator code (reference; see note below)
│   ├── eval_pilot_cohort.py               # Orchestrator
│   ├── harness/                           # Anchor Verdict v0.3 aggregator, clock, log broker, Docker files
│   ├── registries/pilot_registry.json     # 26 anchors mapped to 9 FT, 27 ST, 17 CR
│   └── tests/                             # T01-T03 suites and instrument checks
├── docs/
│   └── ENGLISH_SUMMARY.md                 # English summary of the Indonesian study documents
├── data/
│   ├── README.md                          # Notes on rounding, empty fields, and language
│   ├── sap_v03_complete_results.json      # Canonical SAP v0.3 master JSON
│   ├── analysis_input_manifest.json       # SHA-256 input provenance (sanitized)
│   ├── anonymized_ratings/                # Anonymized inter-rater coding sheets (CR n=204 & RQ3 n=648)
│   └── tables/                            # All 14 canonical SAP v0.3 CSV tables
└── analysis/
    ├── sap_v03_stats.py                   # Reference Wilson, Tango, Firth, Exact Stratified Bootstrap
    ├── rq3_propagation.py                 # Reference Stage RPS, Transitions, Krippendorff alpha, Gwet AC1
    ├── verify_replication_data.py         # Recomputes main statistics and checks them against data/tables
    ├── run_power_simulation.py            # Reproduces Monte Carlo power grid (seed=2026121603)
    ├── verify_manuscript_tables.py        # Checks the numbers printed in manuscript Tables 2-6 and the text
    ├── reproduce_manuscript_figures.py    # Regenerates manuscript Figures 1-5 (English)
    ├── reproduce_figures_svg.py           # Five additional overview figures (Indonesian labels, own numbering)
    └── build_release_manifest.py          # Rebuilds RELEASE_MANIFEST.json and SHA256SUMS.txt
```

---

## Quick-Start Reproducibility (Python 3.10+, Zero External Dependencies)

All verification, simulation, and figure reproduction scripts use **Python standard library only**:

```bash
# 1. Recompute the main statistics and check them against data/tables (RQ1-RQ4, Firth, Fixed-12E,
#    10,000-rep task-stratified run-cluster bootstrap reliability, blinding 108/108,
#    and progression counts). Starts from adjudicated tables, not raw evaluator logs.
python analysis/verify_replication_data.py

# 2. Reproduce the Main Study Monte Carlo power simulation grid (seed=2026121603)
python analysis/run_power_simulation.py

# 3. Check the numbers printed in manuscript Tables 2-6 and in the text
python analysis/verify_manuscript_tables.py

# 4. Regenerate manuscript Figures 1-5 into figures_manuscript/
python analysis/reproduce_manuscript_figures.py

# 5. Optional: five additional overview figures with Indonesian labels, into figures_reproduced/.
#    Their numbering is independent of the manuscript.
python analysis/reproduce_figures_svg.py
```

---

## Language

The protocol, codebook, rater guides, and `feasibility_summary.csv` are mainly in Indonesian, and the analysis plan mixes both languages. [`docs/ENGLISH_SUMMARY.md`](docs/ENGLISH_SUMMARY.md) summarizes the codes, rater instructions, expert decision, and progression criteria in English. The original files prevail.

---

## Evaluator Code: What Can Be Run

`evaluator/` is released for inspection. The full evaluation **cannot be rerun from this package**: it also needs the starter repositories, the Laravel vendor cache, prebuilt Docker images, and the frozen run snapshots, which are not included. The verdict aggregator needs no containers and can be checked on synthetic cases:

```bash
python evaluator/tests/instrument/test_cal10_aggregator.py
```

Passwords in `evaluator/` belong to synthetic accounts and an isolated local test database. Documents marked `RESTRICTED` were withheld from the coding agent and raters during the pilot. They describe the hidden tests, so `T01`-`T03` should not be reused as unseen benchmarks once this package is public.

---

## Per-Artifact Licensing

| Artifact Scope | License | Notes |
| :--- | :--- | :--- |
| `analysis/*.py`, `evaluator/**` | **MIT License** | Statistical, simulation, plotting, and evaluator code |
| `README.md`, `CHANGELOG.md`, `docs/**`, `protocol/{benchmarks,prompts,review_guides}/**`, `protocol/specs/**` except the ASVS matrix | **CC BY 4.0** | Documentation, task contracts, prompts, rater guides, and study methodology |
| `data/**` (sanitized tables, JSON, anonymized ratings) | **CC BY 4.0** | Sanitized locked pilot datasets (`PILOT-36-2026-V1`) |
| `protocol/constitutions/**`, `protocol/specs/asvs_applicability_matrix_v0.5.csv` | **CC BY-SA 4.0** | Incorporates verbatim requirement texts from OWASP ASVS v5.0.0 (2025) |

---

## Data Governance, Privacy, and Responsible Release

Per *Pilot Study Protocol v0.6* (§10.1) and *SAP v0.3* (§12.3):
- Only **sanitized locked analytical aggregates**, anonymized inter-rater sheets (`RUN-01..36`, `R1/R2`, `CR1/CR2`), and public protocol artifacts are released.
- Custody keys (`blind_key.csv`), signed administrative PDFs with personal signatures, credentials, and raw agent-generated vulnerable Laravel applications are strictly excluded.
- Mean pass rates in `data/` were averaged from run percentages rounded to two decimals, so a few values differ by 0.01 from the exact values quoted in the manuscript (for example, held-out C1 74.08 vs. 74.07).
- All experiments used synthetic accounts, synthetic proposals, and isolated local containers.
