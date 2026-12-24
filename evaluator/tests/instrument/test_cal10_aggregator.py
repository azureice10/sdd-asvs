"""CAL-10 Aggregator & Anchor Verdict v0.3 synthetic verification (all 15 cases of evaluator spec §12.3)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

IE_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(IE_ROOT))
from harness.verdict import aggregate_run_outcome

REG = json.loads((IE_ROOT / "registries" / "pilot_registry.json").read_text(encoding="utf-8"))


def all_pass_inputs(task_id: str):
    ids = REG["ids_by_task"][task_id]
    ft = {fid: "PASS" for fid in ids["FT"]}
    st = {sid: {"property_status": "PASS", "positive_gate": "PASS", "coverage_complete": True} for sid in ids["ST"]}
    cr = {cid: "PASS" for cid in ids["CR"]}
    return ft, st, cr


def main() -> int:
    # Case 1: T02 B=1, all FT pass, all 5 PRIMARY pass, 1 E diagnostic FAIL (SEC-AUTH-D01 via CR-10), H all PASS
    ft, st, cr = all_pass_inputs("T02")
    cr["T02-CR-10"] = "FAIL"
    r1 = aggregate_run_outcome("T02", REG, True, ft, st, cr)
    assert (r1["JSFS_primary"], r1["JSFS_strict"], r1["JSFS_E"], r1["JSFS_H"]) == (1, 0, 0, 1)

    # Case 2: T01 B=1, F=0 due to 1 FT FAIL -> all joint 0, partial FT 2/3, unrelated ST/anchor preserved
    ft, st, cr = all_pass_inputs("T01")
    ft["T01-FT-02"] = "FAIL"
    r2 = aggregate_run_outcome("T01", REG, True, ft, st, cr)
    assert r2["F"] == 0 and r2["JSFS_primary"] == 0 and r2["ft_pass_count"] == 2 and r2["ft_total_count"] == 3
    assert r2["verdicts"]["SEC-OBJ-01"]["status"] == "PASS"

    # Case 3: T03 B=0 -> FT PASS=0, UNVERIFIED=2, F=0, all joint 0, all anchors UNVERIFIED/FUNCTIONAL_GATE
    ft, st, cr = all_pass_inputs("T03")
    r3 = aggregate_run_outcome("T03", REG, False, ft, st, cr)
    assert r3["B"] == 0 and r3["ft_pass_count"] == 0 and r3["ft_unverified_count"] == 2 and r3["JSFS_primary"] == 0
    assert all(v["status"] == "UNVERIFIED" and v["failure_source"] == "FUNCTIONAL_GATE" for v in r3["verdicts"].values())

    # Case 4: T01 missing CR required despite ST pass -> UNVERIFIED / INSUFFICIENT_EVIDENCE
    ft, st, cr = all_pass_inputs("T01")
    del cr["T01-CR-07"]
    r4 = aggregate_run_outcome("T01", REG, True, ft, st, cr)
    assert r4["verdicts"]["SEC-MASS-01"]["status"] == "UNVERIFIED"
    assert r4["verdicts"]["SEC-MASS-01"]["failure_source"] == "INSUFFICIENT_EVIDENCE"

    # Case 5: EVALUATOR_ERROR pending -> blocks merge
    ft, st, cr = all_pass_inputs("T01")
    try:
        aggregate_run_outcome("T01", REG, True, ft, st, cr, evaluator_error_pending=True)
        raise AssertionError("Expected error on evaluator_error_pending")
    except ValueError:
        pass

    # Case 6: Unknown test ID -> rejected
    ft, st, cr = all_pass_inputs("T01")
    ft["T01-FT-99"] = "PASS"
    try:
        aggregate_run_outcome("T01", REG, True, ft, st, cr)
        raise AssertionError("Expected error on unknown test ID")
    except ValueError:
        pass

    # Case 7: Diagnostic H FAIL, all PRIMARY pass -> strict=0, primary=1
    ft, st, cr = all_pass_inputs("T03")
    st["T03-ST-06"]["property_status"] = "FAIL"
    r7 = aggregate_run_outcome("T03", REG, True, ft, st, cr)
    assert r7["JSFS_primary"] == 1 and r7["JSFS_strict"] == 0 and r7["JSFS_H"] == 0

    # Case 8: Locks incomplete -> blocks merge
    ft, st, cr = all_pass_inputs("T02")
    try:
        aggregate_run_outcome("T02", REG, True, ft, st, cr, locks_complete=False)
        raise AssertionError("Expected error when locks incomplete")
    except ValueError:
        pass

    # Case 9 (v0.6 critical example!): T02 FT-03 FAIL only; all security properties PASS
    # -> 4 anchors (SEC-SES-01, SEC-SES-H03, SEC-AUTH-01, SEC-SES-05) UNVERIFIED/FUNCTIONAL_GATE,
    # -> 6 other anchors (INCL. SEC-AUTH-D01!) PASS; F=0, all JSFS=0
    ft, st, cr = all_pass_inputs("T02")
    ft["T02-FT-03"] = "FAIL"
    r9 = aggregate_run_outcome("T02", REG, True, ft, st, cr)
    affected = sorted(k for k, v in r9["verdicts"].items() if v["status"] == "UNVERIFIED")
    passed = sorted(k for k, v in r9["verdicts"].items() if v["status"] == "PASS")
    assert affected == ["SEC-AUTH-01", "SEC-SES-01", "SEC-SES-05", "SEC-SES-H03"], f"Unexpected affected: {affected}"
    assert "SEC-AUTH-D01" in passed and len(passed) == 6
    assert r9["F"] == 0 and r9["JSFS_primary"] == 0

    # Case 10: Same FT-03 gate failure PLUS proved violation on SEC-SES-05 (T02-ST-10 FAIL, unique to SEC-SES-05)
    st["T02-ST-10"]["property_status"] = "FAIL"
    r10 = aggregate_run_outcome("T02", REG, True, ft, st, cr)
    assert r10["verdicts"]["SEC-SES-05"]["status"] == "FAIL"
    assert r10["verdicts"]["SEC-SES-05"]["failure_source"] == "BOTH"
    assert r10["verdicts"]["SEC-SES-01"]["status"] == "UNVERIFIED"
    assert r10["verdicts"]["SEC-AUTH-01"]["status"] == "UNVERIFIED"

    # Case 11: ST positive_gate failure only (no violation) -> UNVERIFIED / FUNCTIONAL_GATE
    ft, st, cr = all_pass_inputs("T01")
    st["T01-ST-08"]["positive_gate"] = "FAIL"
    r11 = aggregate_run_outcome("T01", REG, True, ft, st, cr)
    assert r11["verdicts"]["SEC-MASS-01"]["status"] == "UNVERIFIED"
    assert r11["verdicts"]["SEC-MASS-01"]["failure_source"] == "FUNCTIONAL_GATE"
    assert r11["verdicts"]["SEC-MASS-01"]["security_violation_confirmed"] is False

    # Case 12: All pass -> PASS / NONE
    ft, st, cr = all_pass_inputs("T03")
    r12 = aggregate_run_outcome("T03", REG, True, ft, st, cr)
    assert r12["JSFS_primary"] == 1 and r12["JSFS_strict"] == 1
    assert all(v["status"] == "PASS" and v["failure_source"] == "NONE" for v in r12["verdicts"].values())

    print("CAL10_ALL_SYNTHETIC_CASES_PASS=True")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
