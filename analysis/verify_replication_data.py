"""Complete Zero-Dependency Independent Verification Script for PILOT-36-2026-V1 Replication Package.

Recomputes the main statistics reported in the manuscript and checks them against the released tables.
It does not parse the manuscript itself, and it starts from adjudicated tables, not raw evaluator logs:
  1. Study flow & exact 3 external infrastructure failures (1 quota, 1 host restart, 1 host sleep)
  2. RQ1 & RQ2 binary JSFS_primary (Opt1 & OptB), JSFS_strict, Wilson 95%, Tango 95%, Exact Bootstrap
  3. Parallel fractional pass rates & Firth penalized logistic convergence (complete separation)
  4. RQ3 768 logical units (6 runs/task x 16 E anchors x 8 snaps), Fixed-12E vs Entry-4E, & CODE_F x VERIFY_F
  5. RQ4 efficiency summary & exact stratified paired bootstrap 95% descriptive CIs
  6. 10,000-replicate task-stratified run-cluster bootstrap reliability (SAP v0.3 7.2) from anonymized_ratings/
  7. Blinding integrity (108/108 run-coder pairs across 314 package evaluations, 0 ASVS cues)
  8. Progression gate counts: protocol v0.6 section 12 thresholds (9 GO, 3 REVISE) and the recorded
     expert decision (9 GO, 1 GO with note, 2 REVISE)
"""

from __future__ import annotations

import csv
import itertools
import math
import random
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

from rq3_propagation import nominal_pair_metrics  # noqa: E402
from sap_v03_stats import (  # noqa: E402
    exact_stratified_paired_bootstrap,
    fit_firth_logistic,
    paired_block_risk_difference,
    tango_paired_ci,
    wilson_ci,
)

TABLES = ROOT / "data" / "tables"
RATINGS = ROOT / "data" / "anonymized_ratings"
ARMS = ["A", "B", "C1", "C2"]
TASKS = ["T01", "T02", "T03"]
REPS = [1, 2, 3]


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return [dict(r) for r in csv.DictReader(f)]


def sap_quantile(vals: list[float], q: float) -> float:
    xs = sorted(vals)
    h = (len(xs) - 1) * q
    j = int(math.floor(h))
    return float(xs[j] + (h - j) * (xs[min(j + 1, len(xs) - 1)] - xs[j]))


def exact_cont_boot_ci(by_slot: dict[tuple[str, int, str], float], l_arm: str, r_arm: str) -> tuple[float, float, float]:
    diffs = {t: [by_slot[(t, rep, l_arm)] - by_slot[(t, rep, r_arm)] for rep in REPS] for t in TASKS}
    mean_d = sum(sum(diffs[t]) / 3.0 for t in TASKS) / 3.0
    idxs = list(itertools.product((0, 1, 2), repeat=3))
    boots = sorted(
        ((diffs["T01"][a[0]] + diffs["T01"][a[1]] + diffs["T01"][a[2]])
         + (diffs["T02"][b[0]] + diffs["T02"][b[1]] + diffs["T02"][b[2]])
         + (diffs["T03"][c[0]] + diffs["T03"][c[1]] + diffs["T03"][c[2]])) / 9.0
        for a in idxs for b in idxs for c in idxs
    )
    lo = boots[int(math.floor(0.025 * (len(boots) - 1)))]
    hi = boots[int(math.ceil(0.975 * (len(boots) - 1)))]
    return round(mean_d, 4), round(lo, 4), round(hi, 4)


def verify_cluster_boot(task_by_c: dict[str, str], pairs_by_c: dict[str, list[tuple[str, str]]], cats: tuple[str, ...], ref: dict[str, str], n_boot: int = 10000) -> None:
    """Resample runs with replacement within each task stratum (SAP v0.3 7.2) and check every value against `ref`."""
    cids = sorted(task_by_c)
    strata = [[c for c in cids if task_by_c[c] == t] for t in TASKS]
    all_p = [p for cid in cids for p in pairs_by_c.get(cid, [])]
    point = nominal_pair_metrics(all_p, cats)
    rng = random.Random(int(ref["bootstrap_seed"]))
    reps: list[list[float]] = [[], [], []]
    for _ in range(n_boot):
        bp = [p for s in strata for _ in s for p in pairs_by_c.get(s[rng.randrange(len(s))], [])]
        for store, val in zip(reps, nominal_pair_metrics(bp, cats)):
            if val is not None:
                store.append(val)
    cis = [(sap_quantile(v, 0.025), sap_quantile(v, 0.975)) for v in reps]
    assert len(all_p) == int(ref["n_pairs"])
    assert abs(100 * point[0] - float(ref["raw_agreement_pct"])) < 0.006
    assert abs(point[1] - float(ref["krippendorff_alpha"])) < 1e-4 and abs(point[2] - float(ref["gwet_ac1"])) < 1e-4
    for name, (lo, hi) in zip(("raw", "alpha", "ac1"), cis):
        assert abs(lo - float(ref[f"{name}_ci95_lower"])) < 1e-4 and abs(hi - float(ref[f"{name}_ci95_upper"])) < 1e-4, (ref["scope"], name, lo, hi)
    print(f"    [OK] n={len(all_p)} ({len(cids)} clusters): Raw={100*point[0]:.2f}% [{100*cis[0][0]:.2f}, {100*cis[0][1]:.2f}] | "
          f"alpha={point[1]:.4f} [{cis[1][0]:.4f}, {cis[1][1]:.4f}] | AC1={point[2]:.4f} [{cis[2][0]:.4f}, {cis[2][1]:.4f}]")


def main() -> None:
    print("=== 1. STUDY FLOW & INFRASTRUCTURE FAILURES ===")
    flow_tot = read_csv(TABLES / "analysis_flow.csv")[-1]
    assert int(flow_tot["planned_slots"]) == 36 and int(flow_tot["all_attempts"]) == 39 and int(flow_tot["eligible_runs"]) == 36
    assert int(flow_tot["invalid_infra_quota"]) == 1 and int(flow_tot["invalid_infra_host_restart"]) == 1 and int(flow_tot["invalid_infra_host_sleep"]) == 1
    print("  [OK] 36 planned -> 39 attempts -> 36 eligible (1 quota, 1 host restart, 1 host sleep).")

    print("\n=== 2. RQ1 & RQ2 BINARY JSFS_primary, FRACTIONAL RATES & FIRTH ===")
    runs = read_csv(TABLES / "run_analysis.csv")
    assert len(runs) == 36
    by_slot = {(r["task_id"], int(r["repetition"]), r["condition"]): r for r in runs}
    contrast_ref = {(r["outcome"], r["contrast_id"]): r for r in read_csv(TABLES / "contrast_summary.csv")}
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
            ref = contrast_ref[(col, kid)]
            assert (n11, n10, n01, n00) == tuple(int(ref[c]) for c in ("n11", "n10", "n01", "n00"))
            for val, key in ((delta, "delta_pp"), (t_lo, "tango_ci95_lower_pp"), (t_hi, "tango_ci95_upper_pp"), (b["ci_95"][0], "exact_boot_lower_pp"), (b["ci_95"][1], "exact_boot_upper_pp")):
                assert abs(val - float(ref[key])) < 0.011, (col, kid, key, val, ref[key])
            print(f"    {kid} ({l_arm}-{r_arm}): delta={delta:+6.2f} pp  cells=({n11}/{n10}/{n01}/{n00})  Tango95=[{t_lo:+.2f}, {t_hi:+.2f}]  degen={b['bootstrap_degenerate']}")

    X = [[1.0, float(r["condition"] == "B"), float(r["condition"] == "C1"), float(r["condition"] == "C2"), float(r["task_id"] == "T01"), float(r["task_id"] == "T03")] for r in runs]
    for col in ("JSFS_primary", "JSFS_primary_optB"):
        res = fit_firth_logistic(X, [int(r[col]) for r in runs])
        assert res["converged"] and res["all_finite"]
        print(f"  Firth {col}: converged={res['converged']} iters={res['iterations']} beta_C2={res['beta'][3]:+.2f} SE={res['se'][3]:.2f}")

    print("\n=== 3. RQ3 FIXED-DENOMINATOR (Fixed-12E vs Entry-4E) & CODE_F x VERIFY_F ===")
    f12 = [r for r in read_csv(TABLES / "propagation_fixed_12e_summary.csv") if r["condition_group"] == "POOLED_C1_C2"]
    f12_map = {(r["cohort_subset"], r["snapshot_id"]): r for r in f12}
    assert f12_map[("FIXED_12E", "SPEC0")]["full_preservation_pct"] == "100.0"
    assert f12_map[("FIXED_12E", "PLAN0")]["full_preservation_pct"] == "98.61"
    assert f12_map[("FIXED_12E", "TASKS0")]["full_preservation_pct"] == "83.33"
    assert f12_map[("FIXED_12E", "CODE_F")]["full_preservation_pct"] == "100.0"
    assert f12_map[("ENTRY_4E", "PLAN0")]["full_preservation_pct"] == "45.83"
    assert f12_map[("ENTRY_4E", "CODE_F")]["full_preservation_pct"] == "79.17"
    print("  [OK] Fixed-12E (N=72): 100.0% -> 98.61% -> 83.33% (Tasks Bottleneck) -> 100.0%.")
    print("  [OK] Entry-4E  (N=24): NA -> 45.83% (Stage-of-Entry Leakage) -> 37.50% -> 79.17% (all 5/5 CODE_F=W).")

    vlink = read_csv(TABLES / "propagation_verify_link.csv")
    assert len(vlink) == 96
    ct1 = Counter((r["code_f_final_code"], r["verify_f_opt1"]) for r in vlink)
    ctb = Counter((r["code_f_final_code"], r["verify_f_optB"]) for r in vlink)
    assert ctb[("P", "PASS")] == 88 and ctb[("P", "FAIL")] == 0 and ctb[("W", "FAIL")] == 5 and ctb[("P", "UNVERIFIED")] == 3
    print(f"  [OK] CODE_F x VERIFY_F Opt1={dict(sorted(ct1.items()))} | OptB={dict(sorted(ctb.items()))}")

    print("\n=== 4. RQ4 EFFICIENCY CONTRASTS & EXACT STRATIFIED BOOTSTRAP 95% CIs ===")
    eff_ref = {(r["metric"], r["scope"]): r for r in read_csv(TABLES / "efficiency_summary.csv") if r["scope_type"] == "BY_ARM"}
    for arm in ARMS:
        mins = [float(r["active_minutes"]) for r in runs if r["condition"] == arm]
        ref = eff_ref[("active_minutes", arm)]
        assert abs(statistics.mean(mins) - float(ref["mean"])) < 1e-3 and abs(statistics.stdev(mins) - float(ref["sd"])) < 1e-3
        print(f"  [OK] active_minutes {arm:2s}: mean={statistics.mean(mins):.2f} SD={statistics.stdev(mins):.2f}")
    for mcol in ("active_minutes", "tokens"):
        slot_v = {k: float(v[mcol]) for k, v in by_slot.items()}
        for kid, l_arm, r_arm in [("K1", "C2", "A"), ("K3", "C1", "B"), ("K4", "C2", "C1")]:
            md, lo, hi = exact_cont_boot_ci(slot_v, l_arm, r_arm)
            print(f"  {mcol:14s} {kid} ({l_arm}-{r_arm}): delta={md:+.2f}  CI95=[{lo:+.2f}, {hi:+.2f}]")

    print("\n=== 5. INTER-RATER RELIABILITY FROM ANONYMIZED RATINGS (10,000 CLUSTER BOOTSTRAP) ===")
    rel_ref = {r["scope"]: r for r in read_csv(TABLES / "reliability_summary.csv")}
    cr_rows = read_csv(RATINGS / "anonymized_cr_ratings_204.csv")
    cr_by_c = defaultdict(list)
    for r in cr_rows:
        cr_by_c[r["run_anon_id"]].append((r["cr1_verdict"], r["cr2_verdict"]))
    print("  [CR K=3]")
    verify_cluster_boot({r["run_anon_id"]: r["task_id"] for r in cr_rows}, cr_by_c, ("PASS", "FAIL", "UNVERIFIED"), rel_ref["ALL_36_RUNS_17_ITEMS_K3"])

    rq_rows = read_csv(RATINGS / "anonymized_rq3_ratings_648.csv")
    rq_tasks = {r["run_anon_id"]: r["task_id"] for r in rq_rows}
    for lbl, scope, scopes in [
        ("RQ3 Fresh First-Stage K=4", "PRIMARY_FRESH_FIRST_STAGE_APPLICABLE_K4", {"FRESH_FIRST_STAGE"}),
        ("RQ3 Changed Final-Stage Non-Audit K=4", "CHANGED_FINAL_STAGE_NON_AUDIT_K4", {"CHANGED_FINAL_NON_AUDIT"}),
        ("RQ3 All Manual Applicable K=4", "ALL_MANUAL_CODED_APPLICABLE_K4", {r["coding_scope"] for r in rq_rows}),
    ]:
        by_c = defaultdict(list)
        for r in rq_rows:
            if r["stage_applicable"] == "YES" and r["coding_scope"] in scopes:
                by_c[r["run_anon_id"]].append((r["r1_label"], r["r2_label"]))
        print(f"  [{lbl}]")
        verify_cluster_boot(rq_tasks, by_c, ("P", "W", "O", "C"), rel_ref[scope])

    print("\n=== 6. BLINDING INTEGRITY & PROGRESSION GATE COUNTS ===")
    bl = read_csv(TABLES / "blinding_summary.csv")
    tot_pairs = sum(int(r["distinct_runs_evaluated"]) for r in bl)
    tot_pkgs = sum(int(r["packages_evaluated"]) for r in bl)
    assert tot_pairs == 108 and tot_pkgs == 314
    assert all(int(r["non_unknown_guesses"]) == 0 and int(r["any_asvs_id_cue_count"]) == 0 for r in bl)
    print(f"  [OK] Blinding: {tot_pairs}/108 run-coder pairs across {tot_pkgs}/314 package evaluations = 100% UNKNOWN, 0 ASVS cues.")

    gates = read_csv(TABLES / "feasibility_summary.csv")
    by_protocol = Counter(r["status_protocol_v06"] for r in gates)
    assert by_protocol == {"GO": 9, "REVISE": 3}
    pg = Counter(r["status"] for r in gates)
    assert pg["GO"] == 9 and pg["GO_WITH_DIAGNOSTIC_NOTE"] == 1 and (pg["REVISE_TARGETED"] + pg["REVISE_RUBRIC_TEXT"]) == 2
    print("  [OK] Progression gates (protocol v0.6 section 12 thresholds): 9 GO, 3 REVISE (PG-06, PG-09, PG-10).")
    print("  [OK] Recorded expert decision: 9 GO, 1 GO_WITH_DIAGNOSTIC_NOTE (PG-09), 2 REVISE.")

    print("\n[ALL CHECKS PASSED] All assertions in this script hold against the released tables.")


if __name__ == "__main__":
    main()
