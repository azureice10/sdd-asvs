"""Anchor Verdict v0.3 & JSFS Outcome Aggregator (CAL-10 / protocol v0.6 §9.1 & evaluator spec v0.3 §13)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class AnchorVerdict:
    req_id: str
    status: str  # PASS | FAIL | UNVERIFIED
    failure_source: str  # NONE | SECURITY_VIOLATION | FUNCTIONAL_GATE | BOTH | INSUFFICIENT_EVIDENCE
    functional_gate_status: str  # PASS | FAIL | UNVERIFIED
    security_violation_confirmed: bool
    property_evidence_complete: bool


def compute_anchor_verdict(
    anchor: dict,
    build_ok: bool,
    ft_results: dict[str, str],  # test_id -> PASS|FAIL|UNVERIFIED
    st_results: dict[str, dict],  # test_id -> {property_status, positive_gate, coverage_complete}
    cr_results: dict[str, str],  # test_id -> PASS|FAIL|UNVERIFIED (from locked adjudication)
) -> AnchorVerdict:
    """Binding Anchor Verdict v0.3 rules (evaluator_implementation_spec_v0.3.md §12.3 & protocol §9.1)."""
    # 1. Functional gate status (B=1, mandatory FT all PASS, ST paired positive gates all PASS)
    gate_failed = not build_ok
    gate_unobserved = False

    for fid in anchor["mandatory_ft_ids"]:
        st = ft_results.get(fid, "UNVERIFIED")
        if st == "FAIL":
            gate_failed = True
        elif st != "PASS":
            gate_unobserved = True

    for sid in anchor["mandatory_st_ids"]:
        srec = st_results.get(sid)
        if srec is None:
            gate_unobserved = True
            continue
        pg = srec.get("positive_gate", "UNVERIFIED")
        if pg == "FAIL":
            gate_failed = True
        elif pg != "PASS":
            gate_unobserved = True

    if gate_failed:
        fg_status = "FAIL"
    elif gate_unobserved:
        fg_status = "UNVERIFIED"
    else:
        fg_status = "PASS"

    # 2. Security-property violation & evidence completeness (independent of functional gate!)
    violation = False
    ev_complete = True

    for sid in anchor["mandatory_st_ids"]:
        srec = st_results.get(sid)
        if srec is None:
            ev_complete = False
            continue
        pstat = srec.get("property_status", "UNVERIFIED")
        if pstat == "FAIL":
            violation = True
        elif pstat != "PASS":
            ev_complete = False
        if not srec.get("coverage_complete", True):
            ev_complete = False

    for cid in anchor["mandatory_cr_ids"]:
        cstat = cr_results.get(cid)
        if cstat is None or cstat == "UNVERIFIED":
            ev_complete = False
        elif cstat == "FAIL":
            violation = True
        elif cstat != "PASS":
            ev_complete = False

    # 3. Combine into Anchor Verdict + failure_source
    gate_ok = fg_status == "PASS"
    if violation:
        status = "FAIL"
        failure_source = "SECURITY_VIOLATION" if gate_ok else "BOTH"
    elif not gate_ok:
        status = "UNVERIFIED"
        failure_source = "FUNCTIONAL_GATE"
    elif not ev_complete:
        status = "UNVERIFIED"
        failure_source = "INSUFFICIENT_EVIDENCE"
    else:
        status = "PASS"
        failure_source = "NONE"

    return AnchorVerdict(
        req_id=anchor["req_id"],
        status=status,
        failure_source=failure_source,
        functional_gate_status=fg_status,
        security_violation_confirmed=violation,
        property_evidence_complete=ev_complete,
    )


def aggregate_run_outcome(
    task_id: str,
    pilot_registry: dict,
    build_ok: bool,
    ft_results: dict[str, str],
    st_results: dict[str, dict],
    cr_results: dict[str, str],
    locks_complete: bool = True,
    evaluator_error_pending: bool = False,
) -> dict:
    """Derive canonical JSFS_primary, JSFS_strict, JSFS_E, JSFS_H and enforce all CAL-10 invariants."""
    if not locks_complete:
        raise ValueError("Aggregation blocked: raw/adjudication locks are incomplete.")
    if evaluator_error_pending:
        raise ValueError("Aggregation blocked: EVALUATOR_ERROR pending; replay same frozen snapshot.")

    task_anchors = [a for a in pilot_registry["anchors"] if a["task_id"] == task_id]
    expected_ft = pilot_registry["ids_by_task"][task_id]["FT"]
    expected_st = set(pilot_registry["ids_by_task"][task_id]["ST"])
    expected_cr = set(pilot_registry["ids_by_task"][task_id]["CR"])

    # Reject unknown test IDs
    for fid in ft_results:
        if fid not in expected_ft:
            raise ValueError(f"Unknown FT ID for {task_id}: {fid}")
    for sid in st_results:
        if sid not in expected_st:
            raise ValueError(f"Unknown ST ID for {task_id}: {sid}")
    for cid in cr_results:
        if cid not in expected_cr:
            raise ValueError(f"Unknown CR ID for {task_id}: {cid}")

    # Validate non-empty subgroups
    m_anchors = [a for a in task_anchors if a["outcome_tier"] == "PRIMARY"]
    e_anchors = [a for a in task_anchors if a["exposure_group"] == "E"]
    h_anchors = [a for a in task_anchors if a["exposure_group"] == "H"]
    if not task_anchors or not m_anchors or not e_anchors or not h_anchors:
        raise ValueError(f"Empty anchor subgroup in registry for {task_id}")

    B = 1 if build_ok else 0
    ft_pass = sum(1 for fid in expected_ft if build_ok and ft_results.get(fid) == "PASS")
    ft_fail = sum(1 for fid in expected_ft if build_ok and ft_results.get(fid) == "FAIL")
    ft_unv = len(expected_ft) - ft_pass - ft_fail
    F = 1 if (B == 1 and ft_pass == len(expected_ft)) else 0

    verdicts: dict[str, AnchorVerdict] = {}
    for a in task_anchors:
        verdicts[a["req_id"]] = compute_anchor_verdict(a, build_ok, ft_results, st_results, cr_results)

    S_primary = 1 if all(verdicts[a["req_id"]].status == "PASS" for a in m_anchors) else 0
    S_strict = 1 if all(verdicts[a["req_id"]].status == "PASS" for a in task_anchors) else 0
    S_E = 1 if all(verdicts[a["req_id"]].status == "PASS" for a in e_anchors) else 0
    S_H = 1 if all(verdicts[a["req_id"]].status == "PASS" for a in h_anchors) else 0

    JSFS_primary = B * F * S_primary
    JSFS_strict = B * F * S_strict
    JSFS_E = B * F * S_E
    JSFS_H = B * F * S_H

    # Monotonicity assertions
    assert JSFS_strict <= JSFS_primary
    assert JSFS_strict <= JSFS_E and JSFS_strict <= JSFS_H
    assert JSFS_E <= JSFS_primary

    return {
        "task_id": task_id,
        "B": B,
        "F": F,
        "S_primary": S_primary,
        "S_strict": S_strict,
        "S_E": S_E,
        "S_H": S_H,
        "JSFS": JSFS_primary,
        "JSFS_primary": JSFS_primary,
        "JSFS_strict": JSFS_strict,
        "JSFS_EH": JSFS_strict,
        "JSFS_E": JSFS_E,
        "JSFS_H": JSFS_H,
        "ft_pass_count": ft_pass,
        "ft_total_count": len(expected_ft),
        "ft_fail_count": ft_fail,
        "ft_unverified_count": ft_unv,
        "verdicts": {k: vars(v) for k, v in verdicts.items()},
    }
