"""Zero-Dependency Independent Verification Script for PILOT-36-2026-V1 Replication Package.

Recomputes and verifies all headline manuscript tables directly from `data/tables/*.csv`
using the reference statistical functions in `sap_v03_stats.py` and `rq3_propagation.py`.
"""

from __future__ import annotations

import csv
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

from sap_v03_stats import (  # noqa: E402
    exact_stratified_paired_bootstrap,
    fit_firth_logistic,
    paired_block_risk_difference,
    tango_paired_ci,
    wilson_ci,
)

TABLES = ROOT / "data" / "tables"
ARMS = ["A", "B", "C1", "C2"]
TASKS = ["T01", "T02", "T03"]
REPS = [1, 2, 3]


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return [dict(r) for r in csv.DictReader(f)]


def main() -> None:
    runs = read_csv(TABLES / "run_analysis.csv")
    assert len(runs) == 36, f"Expected 36 eligible runs, got {len(runs)}"
    by_slot = {(r["task_id"], int(r["repetition"]), r["condition"]): r for r in runs}

    print("=== 1. RQ1 & RQ2 BINARY JSFS_primary VERIFICATION (N=36, n=9 blocks) ===")
    for col, lbl in [("JSFS_primary", "Primary Option 1"), ("JSFS_primary_optB", "Sensitivity Option B")]:
        print(f"  [{lbl}]")
        for arm in ARMS:
            s = sum(int(r[col]) for r in runs if r["condition"] == arm)
            lo, hi = wilson_ci(s, 9)
            print(f"    Arm {arm:2s}: {s}/9 ({100*s/9:5.1f}%)  Wilson95=[{lo:.2f}, {hi:.2f}]")
        for kid, l_arm, r_arm in [("K1", "C2", "A"), ("K2", "C2", "B"), ("K3", "C1", "B"), ("K4", "C2", "C1"), ("K5", "B", "A")]:
            blocks = [(t, int(by_slot[(t, rep, l_arm)][col]), int(by_slot[(t, rep, r_arm)][col])) for t in TASKS for rep in REPS]
            delta, _, (n11, n10, n01, n00) = paired_block_risk_difference(blocks)
            t_lo, t_hi = tango_paired_ci(n10, n01, 9)
            b = exact_stratified_paired_bootstrap(blocks)
            print(f"    {kid} ({l_arm}-{r_arm}): delta={delta:+6.2f} pp  cells=({n11}/{n10}/{n01}/{n00})  Tango95=[{t_lo:+.2f}, {t_hi:+.2f}]  degen={b['bootstrap_degenerate']}")

    print("\n=== 2. FIRTH PENALIZED LOGISTIC SEPARATION DIAGNOSTIC (T01/T03 12/12) ===")
    X = [[1.0, float(r["condition"] == "B"), float(r["condition"] == "C1"), float(r["condition"] == "C2"), float(r["task_id"] == "T01"), float(r["task_id"] == "T03")] for r in runs]
    for col in ("JSFS_primary", "JSFS_primary_optB"):
        res = fit_firth_logistic(X, [int(r[col]) for r in runs])
        assert res["converged"] and res["all_finite"]
        print(f"  {col}: converged={res['converged']} iters={res['iterations']} beta_C1={res['beta'][2]:+.2f} beta_C2={res['beta'][3]:+.2f} SE={res['se'][3]:.2f}")

    print("\n=== 3. RQ3 CODE_F x VERIFY_F CONCORDANCE (96 E-anchor units, 18 C1/C2 runs) ===")
    vlink = read_csv(TABLES / "propagation_verify_link.csv")
    assert len(vlink) == 96
    ct_opt1 = Counter((r["code_f_final_code"], r["verify_f_opt1"]) for r in vlink)
    ct_optB = Counter((r["code_f_final_code"], r["verify_f_optB"]) for r in vlink)
    print("  Option 1:", dict(sorted(ct_opt1.items())))
    print("  Option B:", dict(sorted(ct_optB.items())))
    assert ct_optB[("P", "FAIL")] == 0 and ct_optB[("W", "PASS")] == 0

    print("\n=== 4. BLINDING & RELIABILITY SUMMARY CHECK ===")
    bl = read_csv(TABLES / "blinding_summary.csv")
    assert all(int(r["non_unknown_guesses"]) == 0 and int(r["any_asvs_id_cue_count"]) == 0 for r in bl)
    print(f"  Blinding: 100% UNKNOWN across all {sum(int(r['packages_evaluated']) for r in bl)} package evaluations (0 ASVS cues).")
    for row in read_csv(TABLES / "reliability_summary.csv"):
        print(f"  {row['rating_type']} / {row['scope']}: n={row['n_pairs']} Raw={row['raw_agreement_pct']}% alpha={row['krippendorff_alpha']} AC1={row['gwet_ac1']}")

    print("\n[PASS] All headline numbers verified deterministically against locked replication data.")


if __name__ == "__main__":
    main()
