# From Constitution to Code: Evaluating Security Requirement Propagation and Compliance in AI-Assisted Spec-Driven Development

[![Cohort](https://img.shields.io/badge/Pilot_Cohort-PILOT--36--2026--V1-0284c7.svg)](data/sap_v03_complete_results.json)
[![Standard](https://img.shields.io/badge/Standard-OWASP_ASVS_v5.0.0-0f766e.svg)](protocol/specs/asvs_applicability_matrix_v0.5.csv)
[![Blinding](https://img.shields.io/badge/Blinding-100%25_UNKNOWN_(0_Cues)-10b981.svg)](data/tables/blinding_summary.csv)
[![License: MIT & CC BY-SA 4.0](https://img.shields.io/badge/License-MIT_%26_CC_BY--SA_4.0-64748b.svg)](LICENSE)

> **Official Replication Package & Preprint Repository**  
> **Indonesian Title:** *Dari Constitution ke Kode: Evaluasi Propagasi dan Pemenuhan Persyaratan Keamanan dalam Pengembangan Perangkat Lunak Berbasis Spesifikasi dengan Bantuan AI*  
> **Authors:** R. Budiarto Hadiprakoso, Girinoto, Hermawan Setiawan — *Politeknik Siber dan Sandi Negara (PoltekSSN), Indonesia*

---

## Overview

This repository provides the **public-safe replication package**, pre-registered experimental artifacts, sanitized locked datasets, publication figures, and zero-dependency Python verification scripts for our controlled randomized complete-block pilot experiment (**`PILOT-36-2026-V1`**, $N = 36$ eligible runs across 9 blocks $\times$ 4 constitution arms).

We investigate how project-level **security constitutions** in AI-assisted Spec-Driven Development (SDD, GitHub Spec Kit) affect:
- **RQ1 (Effectiveness):** Joint functional and security compliance (`JSFS_primary`, `JSFS_strict`, and parallel fractional pass rates) comparing structured OWASP ASVS v5.0.0 rules (**C2**) against neutral (**A**) and generic security (**B**) baselines.
- **RQ2 (Rule Design):** Operational specificity + intrinsic length (**C1 vs. B**) and conceptual headings + labeled structure + ASVS v5.0.0 IDs (**C2 vs. C1**).
- **RQ3 (Security Requirement Propagation):** Semantic preservation (`P/W/O/C/NA/U`) across 8 SDD snapshots (`SPEC0 → SPEC_F → PLAN0 → PLAN_F → TASKS0 → TASKS_F → CODE0 → CODE_F`) and its observational concordance with independent final security verification (`VERIFY_F`).
- **RQ4 (Efficiency):** Active agent runtime, cumulative token consumption (with prompt caching), and `CONVERGE` cycles read jointly alongside security effectiveness.

---

## Headline Empirical Findings (`PILOT-36-2026-V1`)

| Research Question | Key Metric / Control | Observed Pilot Result (`N = 36`, `n = 9` blocks) |
| :--- | :--- | :--- |
| **Integrity & Blinding** | Cryptographic locks (`RUN-P13`) & blind coding | **6/6 locks verified**; **108/108** run–coder pairs `UNKNOWN` (0 ASVS cues); CR $\alpha = 0.848$, RQ3 all-manual $\alpha = 0.804$ (fresh first-stage $\alpha = 0.774$, Gwet's $\text{AC1} = 0.949$); prospective inheritance audit **16/16 (100%)** |
| **RQ1 (Effectiveness)** | `JSFS_primary` (`K1: C2 − A`, `K2: C2 − B`) | **+11.11 pp** Primary Option 1 (`66.7% → 77.8%`, Tango 95% `[−22.1, +43.5]`); **+22.22 pp** Sensitivity Option B (`66.7% → 88.9%`, `[−14.3, +54.7]`); **+6.67 pp** fractional 14 `E` (`88.89% → 95.56%`) |
| **RQ1 (Control Level)** | Non-default `T02 SEC-SES-02` (`ASVS 7.2.4` re-auth rotation) | **0/6 (`A=0/3, B=0/3`) → 5/6 (`C1=3/3, C2=2/3`)**; `T01` & `T03` hit 12/12 ceiling; held-out `H` security event logging hit **0/24 floor** (no spillover) |
| **RQ2 (Rule Design)** | `K5 (B − A)`, `K3 (C1 − B)`, `K4 (C2 − C1)` | Generic `B` = **0.00 pp** over `A`; operational specificity `C1 − B` = **+11.11 / +22.22 pp**; structured + IDs `C2 − C1` = **0.00 pp** binary (**+4.44 pp** fractional 14 `E`) |
| **RQ3 (Propagation)** | 768 logical units (`18` `C1/C2` runs $\times$ `16 E` $\times$ `8` snaps) | **0/768 contradictions** (`C=0`); **U-shaped curve** (`SPEC 100% → PLAN 83–88% → TASKS 71–75% [The Tasks Bottleneck] → CODE 94–96%`); **100% (93/93)** `CODE_F × VERIFY_F` concordance under Option B; **6/6** `PLAN0 → VERIFY_F` correspondence on `SEC-SES-02` |
| **RQ4 (Efficiency)** | Active runtime, tokens & `CONVERGE` cycles | **36/36** completed in 1 `CONVERGE` cycle (95.7–96.1% cache hit); **`C2` fastest & lowest median tokens** (**22.63 min**, **9.44M tokens**) — zero efficiency penalty |

---

## Repository Structure

```text
constitution-to-code-sdd-asvs-pilot/
├── README.md                              # Project overview & quick-start reproduction guide
├── LICENSE                                # MIT (code) + CC BY-SA 4.0 (OWASP ASVS adaptations)
├── CITATION.cff                           # GitHub citation metadata
├── paper/
│   ├── Naskah_Artikel_Lengkap_Constitution_ke_Kode_Pilot_v1.pdf   # 12-page A4 preprint PDF
│   ├── Naskah_Artikel_Lengkap_Constitution_ke_Kode_Pilot_v1.md    # Complete manuscript source
│   └── figures/                           # All 5 publication figures (.svg vector & .png 2x DPI)
├── protocol/
│   ├── constitutions/                     # Frozen constitution variants A, B, C1, C2
│   ├── benchmarks/                        # Public task contracts (T01, T02, T03, S00)
│   └── specs/                             # Pilot protocol v0.6, Codebook v0.5, SAP v0.3, ASVS matrix v0.5, audits
├── data/
│   ├── sap_v03_complete_results.json      # Canonical SAP v0.3 master JSON
│   ├── analysis_input_manifest.json       # SHA-256 input provenance (sanitized)
│   └── tables/                            # All 12 canonical SAP v0.3 §12.1 CSV tables
└── analysis/
    ├── sap_v03_stats.py                   # Reference Wilson, Tango, Firth, Exact Stratified Bootstrap
    ├── rq3_propagation.py                 # Reference Stage RPS, Transitions, Krippendorff alpha, Gwet AC1
    ├── verify_replication_data.py         # Independently recomputes & checks all headline paper numbers
    └── reproduce_figures_svg.py           # Regenerates all 5 publication vector SVGs from data/
```

---

## Quick-Start Reproducibility (Python 3.10+, Zero External Dependencies)

All verification and vector figure generation scripts run using **Python standard library only** (`pip install` not required):

```bash
# 1. Verify all headline statistics, Wilson/Tango intervals, Firth convergence, and RQ3 tables from data/
python analysis/verify_replication_data.py

# 2. Regenerate all 5 publication-grade vector SVG figures into paper/figures_reproduced/
python analysis/reproduce_figures_svg.py
```

---

## Data Governance, Privacy, and Responsible Release

Per *Pilot Study Protocol v0.6* (§10.1) and *SAP v0.3* (§12.3):
- Only **sanitized locked analytical aggregates**, public protocol specifications, and anonymized coder labels (`R1/R2`, `CR1/CR2`) are published.
- Custody keys (`blind_key.csv`), signed administrative PDFs with personal signatures, credentials, and raw agent-generated vulnerable Laravel applications are intentionally excluded.
- All experiments used synthetic accounts, synthetic proposals, and isolated local containers (zero real user or production data).

## Citation

If you use this replication package, protocol, or dataset, please cite using the GitHub **Cite this repository** button (`CITATION.cff`) or:

```bibtex
@misc{hadiprakoso2026constitution,
  title  = {From Constitution to Code: Evaluating Security Requirement Propagation and Compliance in AI-Assisted Spec-Driven Development},
  author = {Hadiprakoso, R. Budiarto and Girinoto and Setiawan, Hermawan},
  year   = {2026},
  institution = {Politeknik Siber dan Sandi Negara (PoltekSSN)},
  note   = {Controlled Pilot Study (PILOT-36-2026-V1) & Replication Package}
}
```
