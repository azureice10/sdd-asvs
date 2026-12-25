"""Check the numbers printed in the manuscript against the released data (standard library only).

Expected values below are typed from the manuscript (revision of 2026-12-25). Each is recomputed from the
run, anchor, or rating level and compared after a single rounding to the printed precision. Covers what
verify_replication_data.py does not: Table 2 (single rounding, per-stage alpha), Table 3 (mean pass rates), Table 4, Table 5,
Table 6 (including K2), and the sensitivity analyses in the text.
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
from rq3_propagation import nominal_pair_metrics, stage_metrics, transition_metrics  # noqa: E402

ARMS, TASKS, REPS = ["A", "B", "C1", "C2"], ["T01", "T02", "T03"], ["1", "2", "3"]
CONTRASTS = {"K1": ("C2", "A"), "K2": ("C2", "B"), "K3": ("C1", "B"), "K4": ("C2", "C1")}
LATE = {"SEC-SES-02", "SEC-SES-03", "SEC-SES-04", "SEC-AUTH-D01"}
checked = 0


def rows(rel: str) -> list[dict[str, str]]:
    with (ROOT / "data" / rel).open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def check(label: str, got: float, printed: str) -> None:
    """`printed` is the manuscript value as a string, so its decimals set the tolerance."""
    global checked
    places = len(printed.split(".")[1]) if "." in printed else 0
    assert abs(got - float(printed)) <= 0.5 * 10 ** -places + 1e-9, f"{label}: data give {got:.6f}, manuscript prints {printed}"
    checked += 1


def contrast(values: dict[tuple[str, str, str], float], left: str, right: str) -> tuple[float, float, float]:
    """Equal-task paired mean difference with the exact stratified bootstrap (27^3 enumeration)."""
    per_task = [[values[(t, r, left)] - values[(t, r, right)] for r in REPS] for t in TASKS]
    means = [[sum(c) / 3 for c in itertools.product(d, repeat=3)] for d in per_task]
    boots = sorted((a + b + c) / 3 for a in means[0] for b in means[1] for c in means[2])
    n = len(boots) - 1
    return statistics.mean(statistics.mean(d) for d in per_task), boots[math.floor(0.025 * n)], boots[math.ceil(0.975 * n)]


def alpha(units: list[dict[str, str]]) -> float | None:
    return nominal_pair_metrics([(u["r1_label"], u["r2_label"]) for u in units])[1]


def main() -> None:
    ratings, cr = rows("anonymized_ratings/anonymized_rq3_ratings_648.csv"), rows("anonymized_ratings/anonymized_cr_ratings_204.csv")
    used = [r for r in ratings if r["stage_applicable"] == "YES"]
    first = [r for r in used if r["coding_scope"] == "FRESH_FIRST_STAGE"]

    print("Table 2 and section 3.1: reliability")
    changed = [r for r in used if r["coding_scope"] == "CHANGED_FINAL_NON_AUDIT"]
    for name, pairs, cats, exp in [
        ("Code review", [(r["cr1_verdict"], r["cr2_verdict"]) for r in cr], ("PASS", "FAIL", "UNVERIFIED"), ("97.06", "0.848", "0.967")),
        ("First snapshots", [(r["r1_label"], r["r2_label"]) for r in first], ("P", "W", "O", "C"), ("95.28", "0.773", "0.949")),
        ("Changed final", [(r["r1_label"], r["r2_label"]) for r in changed], ("P", "W", "O", "C"), ("95.97", "0.844", "0.956")),
        ("All manual", [(r["r1_label"], r["r2_label"]) for r in used], ("P", "W", "O", "C"), ("95.51", "0.804", "0.951")),
    ]:
        po, al, ac = nominal_pair_metrics(pairs, cats)
        for got, e in zip((100 * po, al, ac), exp):
            check(name, got, e)
    for stage, e in [("PLAN", "0.917"), ("TASKS", "0.735"), ("CODE", "0.420")]:
        check(f"alpha {stage}", alpha([r for r in first if r["stage"] == stage]), e)
    assert alpha([r for r in first if r["stage"] == "SPEC"]) is None
    check("share of P ratings", 100 * sum((r["r1_label"] == "P") + (r["r2_label"] == "P") for r in first) / (2 * len(first)), "89")
    assert len(cr) + len(used) == 828

    print("Tables 3 and 4: pass rates and paired contrasts")
    verdicts = rows("tables/anchor_verdicts_v03.csv")
    subsets = {
        "prim": lambda r: r["outcome_tier"] == "PRIMARY", "expl": lambda r: r["exposure_group"] == "E",
        "held": lambda r: r["exposure_group"] == "H", "all": lambda r: True, "open": lambda r: r["baseline_reachable"] == "NO",
    }

    def rate(subset: str, status: str) -> dict[tuple[str, str, str], float]:
        cell = defaultdict(list)
        for r in verdicts:
            if subsets[subset](r):
                cell[(r["task_id"], r["repetition"], r["condition"])].append(r[status] == "PASS")
        return {k: 100 * sum(v) / len(v) for k, v in cell.items()}

    for sub, st, exp in [
        ("prim", "status_opt1", "88.89 88.89 91.11 95.56"), ("prim", "status_optB", "93.33 93.33 93.33 97.78"),
        ("expl", "status_opt1", "88.89 92.06 90.48 93.65"), ("held", "status_opt1", "75.00 72.22 74.07 69.44"),
        ("all", "status_opt1", "82.89 83.88 84.13 83.76"),
    ]:
        v = rate(sub, st)
        for a, e in zip(ARMS, exp.split()):
            check(f"Table 3 {sub} {st} {a}", statistics.mean(v[(t, r, a)] for t in TASKS for r in REPS), e)
    for sub, st, exp in [
        ("prim", "status_opt1", "6.67 0.00 13.33|6.67 0.00 13.33|2.22 -6.67 13.33|4.44 0.00 13.33"),
        ("prim", "status_optB", "4.44 0.00 6.67|4.44 0.00 6.67|0.00 -13.33 6.67|4.44 -6.67 20.00"),
        ("expl", "status_opt1", "4.76 0.00 9.52|1.59 0.00 4.76|-1.59 -9.52 9.52|3.17 -4.76 9.52"),
        ("expl", "status_optB", "3.17 0.00 4.76|0.00 0.00 0.00|-3.17 -14.29 4.76|3.17 -4.76 14.29"),
        ("open", "status_opt1", "2.78 -5.09 10.65|0.46 -2.78 4.17|0.93 -8.33 13.89|-0.46 -9.72 7.87"),
        ("open", "status_optB", "0.93 -5.09 7.87|-1.39 -4.17 0.00|-0.93 -13.89 8.33|-0.46 -10.65 11.11"),
    ]:
        v = rate(sub, st)
        for (k, (left, right)), cell in zip(CONTRASTS.items(), exp.split("|")):
            for got, e in zip(contrast(v, left, right), cell.split()):
                check(f"Table 4 {sub} {st} {k}", got, e)

    print("Section 3.2: planned sensitivity analyses")
    runs = rows("tables/run_analysis.csv")
    for col in ("JSFS_E", "JSFS_E_optB"):
        assert [sum(int(r[col]) for r in runs if r["condition"] == a) for a in ARMS] == [6, 6, 7, 6]
    assert [sum(int(r["JSFS_strict"]) for r in runs if r["condition"] == a) for a in ARMS] == [2, 1, 3, 1]
    for col in ("JSFS_primary", "JSFS_primary_optB"):
        kept = [r for r in runs if r["task_id"] != "T02"]
        assert len({sum(int(r[col]) for r in kept if r["condition"] == a) for a in ARMS}) == 1, "K1-K3 are zero without T02"

    print("Table 5: propagation by snapshot and arm")
    stage = rows("tables/propagation_run_stage.csv")
    for snaps, exp in [
        (("SPEC0", "SPEC_F"), {"C1": "36 0 0 12 100.0 100.0 100.0", "C2": "36 0 0 12 100.0 100.0 100.0"}),
        (("PLAN0", "PLAN_F"), {"C1": "42 3 3 0 87.5 90.5 92.9", "C2": "40 2 6 0 83.3 86.7 88.6"}),
        (("TASKS0",), {"C1": "35 10 3 0 72.9 73.9 84.6", "C2": "34 10 4 0 70.8 73.4 83.5"}),
        (("TASKS_F",), {"C1": "36 9 3 0 75.0 76.1 85.7", "C2": "34 10 4 0 70.8 73.4 83.5"}),
        (("CODE0", "CODE_F"), {"C1": "46 2 0 0 95.8 96.8 98.4", "C2": "45 3 0 0 93.8 95.2 97.6"}),
    ]:
        for snap, arm in itertools.product(snaps, exp):
            sel, e = [r for r in stage if r["snapshot_id"] == snap and r["condition"] == arm], exp[arm].split()
            counts = {c: sum(int(r[c]) for r in sel) for c in ("P", "W", "O", "C", "U", "NA")}
            assert [counts[c] for c in ("P", "W", "O", "NA")] == [int(x) for x in e[:4]] and counts["C"] == counts["U"] == 0
            check(f"Table 5 {snap} {arm} share", 100 * counts["P"] / (counts["P"] + counts["W"] + counts["O"]), e[4])
            per_run = {(r["task_id"], r["repetition"]): stage_metrics([c for c in ("P", "W", "O", "C", "U", "NA") for _ in range(int(r[c]))]) for r in sel}
            for metric, printed in (("full_preservation_pct", e[5]), ("rps_pct", e[6])):
                check(f"Table 5 {snap} {arm} {metric}", statistics.mean(m[metric] for m in per_run.values()), printed)

    print("Section 3.4: transitions and sensitivity of the tasks bottleneck")
    link = rows("tables/propagation_verify_link.csv")
    loss = transition_metrics([(r["plan0_code"], r["tasks0_code"]) for r in link])
    gain = transition_metrics([(r["tasks0_code"], r["code0_code"]) for r in link])
    assert (loss["true_loss_count"], loss["true_loss_denom"]) == (13, 82) and (gain["true_recovery_count"], gain["true_recovery_denom"]) == (22, 27)
    traced = [r for r in first if r["stage"] == "TASKS" and r["req_id"] not in LATE]
    split = [r for r in traced if r["r1_label"] != r["r2_label"]]
    assert len(traced) == 72 and len(split) == 6 and all(r["final_label"] == "W" for r in split)
    assert [sum(r[c] == "P" for r in traced) for c in ("r1_label", "r2_label", "final_label")] == [63, 63, 60]
    check("alpha, 12 traced anchors", alpha(traced), "0.62")
    by_run = defaultdict(list)
    for r in traced:
        by_run[(r["task_id"], r["run_anon_id"])].append((r["r1_label"], r["r2_label"]))
    strata, rng, boots = [[v for k, v in sorted(by_run.items()) if k[0] == t] for t in TASKS], random.Random(1), []
    for _ in range(10000):
        a = nominal_pair_metrics([p for s in strata for _ in s for p in s[rng.randrange(len(s))]])[1]
        if a is not None:
            boots.append(a)
    boots.sort()
    check("alpha CI lower", boots[int(0.025 * (len(boots) - 1))], "0.40")
    check("alpha CI upper", boots[int(0.975 * (len(boots) - 1))], "0.82")
    assert Counter((r["code_f_final_code"], r["verify_f_optB"]) for r in link) == {("P", "PASS"): 88, ("P", "UNVERIFIED"): 3, ("W", "FAIL"): 5}

    print("Table 6: time and tokens")
    for col, div, mean, median, exp in [
        ("active_minutes", 1, "25.76 24.11 26.07 24.01", "25.31 23.56 24.91 22.63", "-1.75 -3.77 0.25|-0.10 -1.76 1.91|1.96 0.15 4.07|-2.06 -4.90 0.69"),
        ("tokens", 1e6, "10.51 9.57 11.41 10.09", "10.88 9.47 9.89 9.44", "-0.42 -1.68 0.85|0.52 -0.81 2.14|1.84 0.12 3.89|-1.32 -3.63 0.91"),
    ]:
        v = {(r["task_id"], r["repetition"], r["condition"]): float(r[col]) / div for r in runs}
        for a, m, md in zip(ARMS, mean.split(), median.split()):
            arm = [v[(t, r, a)] for t in TASKS for r in REPS]
            check(f"{col} mean {a}", statistics.mean(arm), m)
            check(f"{col} median {a}", statistics.median(arm), md)
        for (k, (left, right)), cell in zip(CONTRASTS.items(), exp.split("|")):
            for got, e in zip(contrast(v, left, right), cell.split()):
                check(f"{col} {k}", got, e)
    for a, sd in zip(ARMS, ("3.94", "2.30", "4.90", "3.32")):
        check(f"SD {a}", statistics.stdev(float(r["active_minutes"]) for r in runs if r["condition"] == a), sd)
    assert all(r[c] == "" for r in runs for c in ("cost", "implement_repair_cycles", "converge_repair_cycles", "repair_cycles_total"))

    print(f"[ALL CHECKS PASSED] {checked} printed values match the released data, plus the count checks above.")


if __name__ == "__main__":
    main()
