# Changelog

## v1.1.2-pilot-complete (2026-12-25)
- **Archiving:** added `.zenodo.json` with a single license field so that Zenodo can archive the release. The licenses of the individual files are unchanged. No study content was changed.

## v1.1.1-pilot-complete (manuscript revision, 2026-12-25)
No file in `data/` that holds study results was changed.
- **Corrected rounding:** alpha for first propagation snapshots is reported as 0.773 (unrounded 0.773485), not 0.774. The manuscript also corrects the code-review AC1 (0.967) and the upper limit of its alpha interval (0.906).
- **Disclosures:** joint success over all 16 explicit anchors, the leave-one-task-out result, rater-level results for the tasks bottleneck, and the fields that were not recorded (repair episodes, review time, cost).
- **Progression criteria:** stated that `PG-06` is a judgment of the authors and that `PG-12` rests on partial evidence.
- **Figures:** added `analysis/reproduce_manuscript_figures.py`, which regenerates manuscript Figures 1-5 in English. `reproduce_figures_svg.py` is kept as a set of additional figures with its own numbering.
- **Verification:** added `analysis/verify_manuscript_tables.py` for the numbers printed in Tables 2-6 and the text, and `analysis/build_release_manifest.py` for the checksums.
- **Documentation:** added `docs/ENGLISH_SUMMARY.md` and `data/README.md`; corrected the number of CSV tables (14) and of protocol dimensions (13, condensed to 12).
- **Expert names:** the CAL-12 note now identifies P1 and P2 by initials (G. and H.S.).

## v1.1.0-pilot-complete (manuscript v1.2, 2026-12-24)
- **Repository:** renamed to `sdd-asvs`. The manuscript folder `paper/` is no longer distributed; the figures can be regenerated with `analysis/reproduce_figures_svg.py`, which now writes to `figures_reproduced/`.
- **Consistency review:** added the execution environment, the count of applicable propagation units (720 of 768), and a rounding note to the README; made `CITATION.cff` list all three licenses and removed an empty given name.
- **Supplementary artifacts:** added stage prompts, CR/RQ3 rater guides and sheets, the CAL-12 calibration note, the data dictionary, starter/runner/evaluator specifications, the v0.6 hash manifest, and the evaluator code. Source archive: `SDD_ASVS_Pilot_Supplementary_Artifacts_v1.1.0.zip` (SHA-256 `b5a5eec54f3fe44143e8ce65955a71ad33bce83b51ad166974e8dd27857b0ccd`). CRLF line endings were normalized to LF, so those files hash differently from the archive's own checksum list.
- **Disclosures added to the manuscript:** experts P1 and P2 are co-authors; the S00 RQ3 calibration (alpha = 0.575) was disqualified before the pilot and replaced by a balanced recalibration; the CR guide was internally inconsistent on raw session IDs; five stage prompts were used, not four.
- **Claims:** recalibrated the manuscript, README, and Figures 2, 3, and 5 to the evidence. The `Fixed-12E`/`Entry-4E` split is labeled post-hoc; all fractional `K1-K4` contrasts and all 12 power scenarios are reported.
- **Corrected values:**
  - Table 6 active-minute SDs: A 4.37 -> 3.94, B 2.52 -> 2.30, C1 5.20 -> 4.90, C2 3.66 -> 3.32 (the CSV was already correct).
  - Figure 3: `SEC-SES-04` at `PLAN0` is 3 `W` / 3 `O`, not 2 `W` / 4 `O`.
- **Reliability CIs:** `reliability_summary.csv` and `sap_v03_complete_results.json` now use the run-cluster bootstrap stratified by task required by SAP v0.3 section 7.2 (new field `bootstrap_method`). Point estimates are unchanged. Alpha 95% CIs, previous -> current: fresh first-stage [0.6565, 0.8628] -> [0.6810, 0.8638]; changed final-stage [0.6957, 0.9192] -> [0.7497, 0.9142]; all manual [0.6978, 0.8730] -> [0.7329, 0.8720]; CR [0.8051, 0.9116] -> [0.8053, 0.9065].
- **Progression gates:** added `status_protocol_v06`, which applies the protocol v0.6 section 12 thresholds (9 GO, 3 REVISE). The original `status` and evidence text, including the earlier CI quoted for `PG-09`, are kept as the recorded expert decision.
- **Verification:** `verify_replication_data.py` now asserts binary contrasts, active-minute means and SDs, and all reliability estimates and CIs against the released tables.
- **Checksums:** added `.gitattributes` (LF for text) and regenerated the manifests, so checksums also match on Linux and macOS. The ASVS matrix keeps its original mixed line endings to match the hash in `analysis_input_manifest.json`.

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
