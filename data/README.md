# Notes on the data

The tables are locked outputs of the analysis. They are not edited after release, so the points below explain values that need care.

- **Rounding.** Coefficients are stored with four decimals. Rounding them again can give a wrong third decimal. The unrounded alpha for first propagation snapshots is 0.773485, stored as 0.7735 and reported as 0.773. The code-review AC1 is 0.967457 and is reported as 0.967; the evidence text of `PG-10` still shows 0.968.
- **Repair cycles.** `implement_repair_cycles`, `converge_repair_cycles`, and `repair_cycles_total` in `run_analysis.csv` are empty for all 36 runs because repair episodes were not recorded. `missing_telemetry_flag` is `false` in those rows; it does not cover the repair or cost fields.
- **Cost.** `cost` is empty because the runs used a flat-rate subscription.
- **Review time.** The time raters spent was not recorded, so `PG-12` rests on run time and completion of the planned reviews.
- **`status_protocol_v06` for `PG-06`.** The value `REVISE` is the authors' judgment. Protocol section 12 accepts authentic high scores and does not require revision for them.
- **Language.** `feasibility_summary.csv` is in Indonesian. See [`docs/ENGLISH_SUMMARY.md`](../docs/ENGLISH_SUMMARY.md).
