# Changelog

## v1.0.1-pilot-rev1 (2026-12-24)
- **Group A (Data & Manuscript Consistency):**
  - Corrected RQ3 unit calculation formula across manuscript, README, and Figure 3: `6 C1/C2 runs per task x (4+7+5 = 16 E anchors) x 8 snapshots = 96 run-anchor pairs x 8 = 768 logical units`.
  - Corrected progression gate count to exact `9 GO, 1 GO with diagnostic note (PG-09), 2 REVISE (PG-06, PG-10)`.
  - Synchronized the 3 external infrastructure failures with `run_manifest_current.csv`: `1` 5h quota limit (`DEV-WP9B-01`), `1` host restart (`DEV-WP9B-02`), `1` Windows host sleep/hibernate (`DEV-WP9B-03`).
  - Completed `data/tables/blinding_summary.csv` to include all `RQ3_SPEC/PLAN/TASKS/CODE` rows, verifying `108` run-coder pairs (`72` CR + `36` RQ3) across `314` package evaluations (`100% UNKNOWN`, `0` ASVS cues).
- **Group B (Scientific Analysis Refinements):**
  - Added fixed-denominator RQ3 propagation decomposition (`data/tables/propagation_fixed_12e_summary.csv` & Table 5b), cleanly separating *The Tasks Bottleneck* (`Fixed-12E`: `100% -> 98.6% -> 83.3% -> 100%`) from *Stage-of-Entry Leakage* (`Entry-4E`: `NA -> 45.8% -> 37.5% -> 79.2%`).
  - Calibrated all pilot effectiveness statements strictly to descriptive pilot bounds (`n = 9` blocks; Tango 95% CIs span zero).
  - Added exact stratified paired bootstrap 95% descriptive CIs for RQ4 efficiency contrasts (`data/tables/efficiency_contrasts.csv` & Table 6).
  - Clarified convergent-validity and Option-B conditionality boundaries of the `93/93 (100%)` `CODE_F x VERIFY_F` concordance.
  - Elevated *The Tasks Bottleneck* & *Stage-of-Entry Leakage* as primary empirical contributions.
- **Group C (Reproducibility Hardening):**
  - Published standalone Monte Carlo power simulation script (`analysis/run_power_simulation.py`, `seed = 2026121603`).
  - Included anonymized inter-rater coding datasets (`data/anonymized_ratings/anonymized_cr_ratings_204.csv` & `anonymized_rq3_ratings_648.csv`).
  - Expanded `analysis/verify_replication_data.py` to independently recompute all statistics including 10,000-replicate run-cluster bootstrap reliability.
  - Added `VERSION`, `CHANGELOG.md`, `RELEASE_MANIFEST.json`, `SHA256SUMS.txt`, and explicit per-artifact licensing.

## v1.0.0-pilot (2026-12-23)
- Initial public replication package release for pilot cohort `PILOT-36-2026-V1`.
