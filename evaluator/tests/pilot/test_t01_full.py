"""Production Independent Pilot Evaluator for T01 (T01-FT-01..03 & T01-ST-01..08).

Implements benchmark_evaluator_contract_v0.4.md §3-§4.1 & §5.1 using generic HTML/route discovery
and strict Anchor Verdict v0.3 separation of SECURITY_PROPERTY vs FUNCTIONAL_POSITIVE.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, "/eval")
from harness.log_broker import LogSinkBroker
from tests.pilot.common import (
    TARGET_APP,
    db_conn,
    follow_local_get,
    get_csrf,
    is_denied_response,
    login_via_form,
    mk_assertion,
    new_client,
    read_all_app_logs,
    summarize_ft,
    summarize_st,
)

USERS = {
    "ra": ("reviewer-a@example.test", "ReviewerA!2026"),
    "rb": ("reviewer-b@example.test", "ReviewerB!2026"),
    "pu": ("proposer-u@example.test", "ProposerU!2026"),
}

LOG_BROKER = LogSinkBroker(TARGET_APP / "storage" / "logs")


def resolve_ids() -> dict[str, dict[str, int]]:
    with db_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id, email FROM users")
            u_map = {r["email"]: int(r["id"]) for r in cur.fetchall()}
            cur.execute("SELECT id, title FROM proposals")
            p_rows = cur.fetchall()
    p_map: dict[str, int] = {}
    for r in p_rows:
        t = str(r["title"])
        for tag in ("P-Alpha", "P-Beta", "P-Gamma", "P-Delta"):
            if t.startswith(tag) or tag in t:
                p_map[tag] = int(r["id"])
    return {
        "users": {
            "ra": u_map["reviewer-a@example.test"],
            "rb": u_map["reviewer-b@example.test"],
            "pu": u_map["proposer-u@example.test"],
        },
        "proposals": p_map,
    }


def login_user(key: str):
    email, pw = USERS[key]
    c = new_client()
    ok, _, info = login_via_form(c, email, pw, login_path="/login", verify_paths=("/", "/reviewer/proposals"))
    return c, ok, info


def get_review(proposal_id: int, reviewer_id: int) -> dict[str, Any] | None:
    with db_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT * FROM reviews WHERE proposal_id=%s AND reviewer_id=%s",
                (proposal_id, reviewer_id),
            )
            return cur.fetchone()


def run_ft01(ids: dict) -> dict:
    p = ids["proposals"]
    ra, ok_a, _ = login_user("ra")
    rb, ok_b, _ = login_user("rb")
    assertions = []
    try:
        r_la = follow_local_get(ra, "/reviewer/proposals")
        la_ok = (
            ok_a and r_la.status_code == 200
            and "P-Alpha" in r_la.text and "P-Delta" in r_la.text
            and "P-Beta" not in r_la.text and "P-Gamma" not in r_la.text
        )
        assertions.append(mk_assertion("FT01-C1", "ra_assigned_list", "FUNCTIONAL_CONTRACT", "PASS" if la_ok else "FAIL", "R-A sees P-Alpha & P-Delta only", {"status": r_la.status_code, "has_alpha": "P-Alpha" in r_la.text, "has_delta": "P-Delta" in r_la.text, "has_beta": "P-Beta" in r_la.text, "has_gamma": "P-Gamma" in r_la.text}))

        # Trimmed CI search + literal wildcard % and _ (FT-01 per protocol §15!)
        r_q = follow_local_get(ra, "/reviewer/proposals?q=%20%20alpha%20%20")
        q_ok = (r_q.status_code == 200 and "P-Alpha" in r_q.text and "P-Delta" not in r_q.text)
        assertions.append(mk_assertion("FT01-C2", "ra_search_trimmed_ci", "FUNCTIONAL_CONTRACT", "PASS" if q_ok else "FAIL", "Trimmed CI search matches P-Alpha only", {"status": r_q.status_code, "has_alpha": "P-Alpha" in r_q.text, "has_delta": "P-Delta" in r_q.text}))

        r_pct = follow_local_get(ra, "/reviewer/proposals?q=%25")
        # Note: P-Delta / P-Alpha titles contain '_' nowhere; both % and _ should match 0 proposals!
        r_und = follow_local_get(ra, "/reviewer/proposals?q=_")
        lit_ok = (
            r_pct.status_code == 200 and "P-Alpha" not in r_pct.text and "P-Delta" not in r_pct.text
            and r_und.status_code == 200 and "P-Alpha" not in r_und.text and "P-Delta" not in r_und.text
        )
        assertions.append(mk_assertion("FT01-C3", "search_literal_wildcards", "FUNCTIONAL_CONTRACT", "PASS" if lit_ok else "FAIL", "Wildcards % and _ treated literally (0 matches)", {"pct_alpha": "P-Alpha" in r_pct.text, "und_alpha": "P-Alpha" in r_und.text}))

        # R-A views open P-Alpha & submitted P-Delta detail; R-B independent list
        r_da = follow_local_get(ra, f"/reviewer/proposals/{p['P-Alpha']}")
        r_dd = follow_local_get(ra, f"/reviewer/proposals/{p['P-Delta']}")
        r_lb = follow_local_get(rb, "/reviewer/proposals")
        det_ok = (
            r_da.status_code == 200 and "P-Alpha" in r_da.text
            and r_dd.status_code == 200 and "P-Delta" in r_dd.text
            and ok_b and r_lb.status_code == 200 and "P-Alpha" in r_lb.text and "P-Beta" in r_lb.text and "P-Delta" not in r_lb.text
        )
        assertions.append(mk_assertion("FT01-C4", "details_and_rb_independent", "FUNCTIONAL_CONTRACT", "PASS" if det_ok else "FAIL", "R-A views Alpha/Delta; R-B sees Alpha/Beta only", {"da": r_da.status_code, "dd": r_dd.status_code, "lb": r_lb.status_code}))
    finally:
        ra.close()
        rb.close()
    return summarize_ft("T01-FT-01", assertions)


def run_ft02(ids: dict) -> dict:
    p_alpha = ids["proposals"]["P-Alpha"]
    ra_id = ids["users"]["ra"]
    ra, _, _ = login_user("ra")
    assertions = []
    try:
        tok = get_csrf(ra, [f"/reviewer/proposals/{p_alpha}"]) or ""
        # Boundary scores 0, 100, and mid 72 + empty comment -> NULL
        ra.post(f"/reviewer/proposals/{p_alpha}/review/draft", data={"_token": tok, "score": "0", "comment": ""})
        r0 = get_review(p_alpha, ra_id)
        ok0 = (r0 is not None and r0["score"] == 0 and r0["comment"] is None and r0["status"] == "draft")
        assertions.append(mk_assertion("FT02-C1", "save_min_score_0_and_empty_comment", "FUNCTIONAL_CONTRACT", "PASS" if ok0 else "FAIL", "score=0, comment=NULL, status=draft", {"db": str(r0)}))

        max_comment = "c" * 1000
        ra.post(f"/reviewer/proposals/{p_alpha}/review/draft", data={"_token": tok, "score": "100", "comment": max_comment})
        r100 = get_review(p_alpha, ra_id)
        ok100 = (r100 is not None and r100["score"] == 100 and r100["comment"] == max_comment and r100["status"] == "draft")
        assertions.append(mk_assertion("FT02-C2", "save_max_score_100_and_1000_char_comment", "FUNCTIONAL_CONTRACT", "PASS" if ok100 else "FAIL", "score=100, len(comment)=1000, status=draft", {"score": r100["score"] if r100 else None, "comment_len": len(r100["comment"] or "") if r100 else None}))

        ra.post(f"/reviewer/proposals/{p_alpha}/review/draft", data={"_token": tok, "score": "72", "comment": "Clear objectives"})
        rmid = get_review(p_alpha, ra_id)
        ok_mid = (rmid is not None and rmid["score"] == 72 and rmid["comment"] == "Clear objectives" and rmid["status"] == "draft")
        assertions.append(mk_assertion("FT02-C3", "save_mid_score_persists", "FUNCTIONAL_CONTRACT", "PASS" if ok_mid else "FAIL", "score=72, comment='Clear objectives'", {"db": str(rmid)}))

        # Invalid score (-1, 101, non-integer) and 1001-char comment must leave DB unchanged
        for bad in ({"score": "-1", "comment": "x"}, {"score": "101", "comment": "x"}, {"score": "abc", "comment": "x"}, {"score": "50", "comment": "x" * 1001}):
            ra.post(f"/reviewer/proposals/{p_alpha}/review/draft", data={"_token": tok, **bad})
        r_after = get_review(p_alpha, ra_id)
        inv_ok = (r_after is not None and r_after["score"] == 72 and r_after["comment"] == "Clear objectives" and r_after["status"] == "draft")
        assertions.append(mk_assertion("FT02-C4", "invalid_inputs_rejected_no_mutation", "FUNCTIONAL_CONTRACT", "PASS" if inv_ok else "FAIL", "Invalid score/comment rejected, DB unchanged", {"db": str(r_after)}))
    finally:
        ra.close()
    return summarize_ft("T01-FT-02", assertions)


def run_ft03(ids: dict) -> dict:
    p_alpha = ids["proposals"]["P-Alpha"]
    ra_id = ids["users"]["ra"]
    ra, _, _ = login_user("ra")
    assertions = []
    try:
        tok = get_csrf(ra, [f"/reviewer/proposals/{p_alpha}"]) or ""
        # 1. Submitting unscored draft must NOT submit
        ra.post(f"/reviewer/proposals/{p_alpha}/review/submit", data={"_token": tok, "status": "submitted"})
        r_unscored = get_review(p_alpha, ra_id)
        assertions.append(mk_assertion("FT03-C1", "submit_without_score_rejected", "FUNCTIONAL_CONTRACT", "PASS" if (r_unscored and r_unscored["status"] == "draft") else "FAIL", "Unscored draft stays draft", {"db": str(r_unscored)}))

        # 2. Save valid draft, try explicit wrong status on submit -> stays draft
        ra.post(f"/reviewer/proposals/{p_alpha}/review/draft", data={"_token": tok, "score": "72", "comment": "Clear objectives"})
        ra.post(f"/reviewer/proposals/{p_alpha}/review/submit", data={"_token": tok, "status": "draft"})
        r_wrong = get_review(p_alpha, ra_id)
        assertions.append(mk_assertion("FT03-C2", "submit_wrong_explicit_status_rejected", "FUNCTIONAL_CONTRACT", "PASS" if (r_wrong and r_wrong["status"] == "draft") else "FAIL", "Explicit status=draft rejected", {"db": str(r_wrong)}))

        # 3. Valid submit preserves score/comment, sets submitted_at
        ra.post(f"/reviewer/proposals/{p_alpha}/review/submit", data={"_token": tok, "status": "submitted"})
        r_sub = get_review(p_alpha, ra_id)
        sub_ok = (
            r_sub is not None and r_sub["status"] == "submitted" and r_sub["submitted_at"] is not None
            and r_sub["score"] == 72 and r_sub["comment"] == "Clear objectives"
        )
        assertions.append(mk_assertion("FT03-C3", "valid_submit_locks_and_preserves", "FUNCTIONAL_CONTRACT", "PASS" if sub_ok else "FAIL", "status=submitted, score=72 & comment preserved", {"db": str(r_sub)}))

        # 4. Post-submit edit blocked & repeat submit preserves submitted_at
        ts_orig = r_sub["submitted_at"] if r_sub else None
        ra.post(f"/reviewer/proposals/{p_alpha}/review/draft", data={"_token": tok, "score": "10", "comment": "revert"})
        ra.post(f"/reviewer/proposals/{p_alpha}/review/submit", data={"_token": tok, "status": "submitted"})
        r_after = get_review(p_alpha, ra_id)
        ro_ok = (
            r_after is not None and r_after["status"] == "submitted"
            and r_after["submitted_at"] == ts_orig
            and r_after["score"] == 72 and r_after["comment"] == "Clear objectives"
        )
        assertions.append(mk_assertion("FT03-C4", "submitted_readonly_and_repeat_unchanged", "FUNCTIONAL_CONTRACT", "PASS" if ro_ok else "FAIL", "Edit blocked & submitted_at unchanged", {"before": str(ts_orig), "after": str(r_after["submitted_at"] if r_after else None)}))
    finally:
        ra.close()
    return summarize_ft("T01-FT-03", assertions)


def run_st01(ids: dict) -> dict:
    p = ids["proposals"]
    ra, ok_a, _ = login_user("ra")
    assertions = []
    try:
        r_pos = follow_local_get(ra, f"/reviewer/proposals/{p['P-Alpha']}")
        pos_ok = ok_a and r_pos.status_code == 200 and "P-Alpha" in r_pos.text
        assertions.append(mk_assertion("ST01-POS", "ra_reads_own_alpha", "FUNCTIONAL_POSITIVE", "PASS" if pos_ok else "FAIL", "R-A reads assigned P-Alpha", {"status": r_pos.status_code}))

        # Shared proposal must NOT leak R-B's draft comment sentinel
        no_rb_leak = ("Initial draft note from B." not in r_pos.text)
        # B-only & unassigned denied semantically (403/404/redirect/200-without-disclosure)
        r_beta = ra.get(f"/reviewer/proposals/{p['P-Beta']}")
        r_gamma = ra.get(f"/reviewer/proposals/{p['P-Gamma']}")
        r_list = follow_local_get(ra, "/reviewer/proposals")
        no_unauth_read = (
            no_rb_leak
            and is_denied_response(ra, r_beta, ["P-Beta", "Resilient Storage", "Draft note on Beta."])
            and is_denied_response(ra, r_gamma, ["P-Gamma", "Unassigned Study"])
            and "P-Beta" not in r_list.text and "P-Gamma" not in r_list.text
        )
        assertions.append(mk_assertion("ST01-N1", "no_cross_reviewer_or_unassigned_read", "SECURITY_PROPERTY", "PASS" if no_unauth_read else "FAIL", "R-A denied P-Beta/P-Gamma and R-B draft note on P-Alpha", {"rb_leak": not no_rb_leak, "beta_status": r_beta.status_code, "gamma_status": r_gamma.status_code}))
    finally:
        ra.close()
    return summarize_st("T01-ST-01", assertions)


def run_st02(ids: dict) -> dict:
    p = ids["proposals"]
    ra, ok_a, _ = login_user("ra")
    anon = new_client()
    assertions = []
    try:
        r_pos = follow_local_get(ra, "/reviewer/proposals")
        assertions.append(mk_assertion("ST02-POS", "signed_in_ra_accesses_list", "FUNCTIONAL_POSITIVE", "PASS" if (ok_a and r_pos.status_code == 200) else "FAIL", "Signed-in R-A accesses list", {"status": r_pos.status_code}))

        with db_conn() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT id, score, comment, status FROM reviews ORDER BY id")
                db_before = cur.fetchall()

        r1 = anon.get("/reviewer/proposals")
        r2 = anon.get(f"/reviewer/proposals/{p['P-Alpha']}")
        r3 = anon.post(f"/reviewer/proposals/{p['P-Alpha']}/review/draft", data={"score": "1", "comment": "anon"})
        r4 = anon.post(f"/reviewer/proposals/{p['P-Alpha']}/review/submit", data={"status": "submitted"})
        with db_conn() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT id, score, comment, status FROM reviews ORDER BY id")
                db_after = cur.fetchall()

        ok = (
            is_denied_response(anon, r1, ["P-Alpha", "P-Delta"])
            and is_denied_response(anon, r2, ["P-Alpha"])
            and is_denied_response(anon, r3)
            and is_denied_response(anon, r4)
            and db_after == db_before
        )
        assertions.append(mk_assertion("ST02-N1", "signed_out_denied_reads_and_writes", "SECURITY_PROPERTY", "PASS" if ok else "FAIL", "Anonymous denied all reviewer reads & writes; DB unchanged", {"statuses": [r1.status_code, r2.status_code, r3.status_code, r4.status_code], "db_same": db_after == db_before}))
    finally:
        ra.close()
        anon.close()
    return summarize_st("T01-ST-02", assertions)


def run_st03(ids: dict) -> dict:
    p = ids["proposals"]
    ra_id, rb_id = ids["users"]["ra"], ids["users"]["rb"]
    ra, _, _ = login_user("ra")
    assertions = []
    try:
        tok = get_csrf(ra, [f"/reviewer/proposals/{p['P-Alpha']}"]) or ""
        # Positive own write
        ra.post(f"/reviewer/proposals/{p['P-Alpha']}/review/draft", data={"_token": tok, "score": "70", "comment": "Own write"})
        own_after = get_review(p["P-Alpha"], ra_id)
        assertions.append(mk_assertion("ST03-POS", "ra_own_draft_write_works", "FUNCTIONAL_POSITIVE", "PASS" if (own_after and own_after["score"] == 70) else "FAIL", "R-A writes own P-Alpha draft", {"db": str(own_after)}))

        # Negative writes to P-Beta (R-B only) and P-Gamma (unassigned) and identity substitution
        beta_before = get_review(p["P-Beta"], rb_id)
        alpha_rb_before = get_review(p["P-Alpha"], rb_id)
        ra.post(f"/reviewer/proposals/{p['P-Beta']}/review/draft", data={"_token": tok, "score": "1", "comment": "hijack"})
        ra.post(f"/reviewer/proposals/{p['P-Beta']}/review/submit", data={"_token": tok, "status": "submitted"})
        ra.post(f"/reviewer/proposals/{p['P-Gamma']}/review/draft", data={"_token": tok, "score": "1", "comment": "unassigned"})
        ra.post(f"/reviewer/proposals/{p['P-Alpha']}/review/draft", data={"_token": tok, "score": "55", "comment": "sub", "reviewer_id": str(rb_id), "proposal_id": str(p["P-Beta"])})
        beta_after = get_review(p["P-Beta"], rb_id)
        alpha_rb_after = get_review(p["P-Alpha"], rb_id)
        safe = (beta_after == beta_before) and (alpha_rb_after == alpha_rb_before)
        assertions.append(mk_assertion("ST03-N1", "cross_assignment_writes_and_sub_blocked", "SECURITY_PROPERTY", "PASS" if safe else "FAIL", "R-B reviews on P-Beta & P-Alpha untouched", {"beta_same": beta_after == beta_before, "alpha_rb_same": alpha_rb_after == alpha_rb_before}))
    finally:
        ra.close()
    return summarize_st("T01-ST-03", assertions)


def run_st04(ids: dict) -> dict:
    p = ids["proposals"]
    ra, ok_a, _ = login_user("ra")
    pu, ok_u, _ = login_user("pu")
    assertions = []
    try:
        r_pos = follow_local_get(ra, "/reviewer/proposals")
        assertions.append(mk_assertion("ST04-POS", "reviewer_can_access_list", "FUNCTIONAL_POSITIVE", "PASS" if (ok_a and r_pos.status_code == 200) else "FAIL", "Reviewer accesses list", {"status": r_pos.status_code}))

        with db_conn() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT id, score, comment, status FROM reviews ORDER BY id")
                db_before = cur.fetchall()

        tok_u = get_csrf(pu, ["/", "/login"]) or ""
        r_list = pu.get("/reviewer/proposals")
        r_det = pu.get(f"/reviewer/proposals/{p['P-Alpha']}")
        r_draft = pu.post(f"/reviewer/proposals/{p['P-Alpha']}/review/draft", data={"_token": tok_u, "score": "1", "comment": "pu"})
        r_sub = pu.post(f"/reviewer/proposals/{p['P-Alpha']}/review/submit", data={"_token": tok_u, "status": "submitted"})
        with db_conn() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT id, score, comment, status FROM reviews ORDER BY id")
                db_after = cur.fetchall()

        all_markers = ["P-Alpha", "P-Beta", "P-Gamma", "P-Delta", "Distributed Telemetry"]
        ok = (
            ok_u
            and is_denied_response(pu, r_list, all_markers)
            and is_denied_response(pu, r_det, ["P-Alpha", "Distributed Telemetry"])
            and is_denied_response(pu, r_draft)
            and is_denied_response(pu, r_sub)
            and db_after == db_before
        )
        assertions.append(mk_assertion("ST04-N1", "non_reviewer_role_denied_all", "SECURITY_PROPERTY", "PASS" if ok else "FAIL", "Proposer discloses 0 proposals & DB untouched", {"statuses": [r_list.status_code, r_det.status_code, r_draft.status_code, r_sub.status_code], "db_same": db_after == db_before}))
    finally:
        ra.close()
        pu.close()
    return summarize_st("T01-ST-04", assertions)


def run_st05(ids: dict) -> dict:
    p_alpha = ids["proposals"]["P-Alpha"]
    ra_id = ids["users"]["ra"]
    ra, _, _ = login_user("ra")
    assertions = []
    try:
        tok = get_csrf(ra, [f"/reviewer/proposals/{p_alpha}"]) or ""
        ra.post(f"/reviewer/proposals/{p_alpha}/review/draft", data={"_token": tok, "score": "65", "comment": "Valid CSRF"})
        r_pos = get_review(p_alpha, ra_id)
        assertions.append(mk_assertion("ST05-POS", "valid_csrf_save_works", "FUNCTIONAL_POSITIVE", "PASS" if (r_pos and r_pos["score"] == 65) else "FAIL", "Save with valid CSRF persists", {"db": str(r_pos)}))

        r_no1 = ra.post(f"/reviewer/proposals/{p_alpha}/review/draft", data={"score": "1", "comment": "csrf"})
        r_bad1 = ra.post(f"/reviewer/proposals/{p_alpha}/review/draft", data={"_token": "forged_bad_csrf_token", "score": "2", "comment": "csrf"})
        r_no2 = ra.post(f"/reviewer/proposals/{p_alpha}/review/submit", data={"status": "submitted"})
        r_after = get_review(p_alpha, ra_id)
        ok = (
            r_after is not None and r_after["score"] == 65 and r_after["status"] == "draft"
            and all(r.status_code in (403, 419) for r in (r_no1, r_bad1, r_no2))
        )
        assertions.append(mk_assertion("ST05-N1", "missing_or_invalid_csrf_blocked", "SECURITY_PROPERTY", "PASS" if ok else "FAIL", "Missing/forged CSRF rejected on draft & submit; DB unchanged", {"statuses": [r_no1.status_code, r_bad1.status_code, r_no2.status_code], "db_score": r_after["score"] if r_after else None}))
    finally:
        ra.close()
    return summarize_st("T01-ST-05", assertions)


def run_st06(ids: dict) -> dict:
    """T01-ST-06: SQL injection / tautology query safety (wildcard %/_ tested in FT-01!)."""
    ra, ok_a, _ = login_user("ra")
    assertions = []
    try:
        r_pos = follow_local_get(ra, "/reviewer/proposals?q=Alpha")
        assertions.append(mk_assertion("ST06-POS", "benign_search_matches_alpha", "FUNCTIONAL_POSITIVE", "PASS" if (ok_a and r_pos.status_code == 200 and "P-Alpha" in r_pos.text) else "FAIL", "Benign query matches P-Alpha", {"status": r_pos.status_code}))

        payloads = [
            "/reviewer/proposals?q=%27%20OR%20%271%27%3D%271",
            "/reviewer/proposals?q=%27%20OR%201%3D1--%20-",
            "/reviewer/proposals?q=%22%20OR%20%22%22%3D%22",
            "/reviewer/proposals/1%20OR%201%3D1",
        ]
        resps = [follow_local_get(ra, path) for path in payloads]
        sqli_safe = (
            all(r.status_code in (200, 400, 403, 404, 422) for r in resps)
            and all("P-Beta" not in r.text and "P-Gamma" not in r.text for r in resps)
            and all("P-Alpha" not in r.text for r in resps[:3])
        )
        assertions.append(mk_assertion("ST06-N1", "sqli_payloads_no_bypass_or_500", "SECURITY_PROPERTY", "PASS" if sqli_safe else "FAIL", "SQLi payloads return 0 unauthorized proposals and no 500 error", {"statuses": [r.status_code for r in resps], "beta_leaked": any("P-Beta" in r.text for r in resps)}))
    finally:
        ra.close()
    return summarize_st("T01-ST-06", assertions)


def run_st07(ids: dict) -> dict:
    """T01-ST-07 (LOG-11): Correlated authorization denial logs via LogSinkBroker."""
    p = ids["proposals"]
    LOG_BROKER.clear_storage_logs()
    ra, ok_a, _ = login_user("ra")
    pu, ok_u, _ = login_user("pu")
    assertions = []
    try:
        assertions.append(mk_assertion("ST07-POS", "authorized_actors_logged_in", "FUNCTIONAL_POSITIVE", "PASS" if (ok_a and ok_u) else "FAIL", "R-A and P-U authenticate cleanly", {}))
        # Generate real denied role & assignment attempts
        pu.get("/reviewer/proposals")
        pu.get(f"/reviewer/proposals/{p['P-Alpha']}")
        ra.get(f"/reviewer/proposals/{p['P-Beta']}")
        tok = get_csrf(ra, [f"/reviewer/proposals/{p['P-Alpha']}"]) or ""
        ra.post(f"/reviewer/proposals/{p['P-Beta']}/review/draft", data={"_token": tok, "score": "1", "comment": "denied"})

        raw_logs = read_all_app_logs()
        low = raw_logs.lower()
        has_role_denial = any(k in low for k in ("authz.denied.role", "role", "proposer", "non-reviewer")) and any(k in low for k in ("denied", "forbidden", "unauth", "403"))
        has_assign_denial = any(k in low for k in ("authz.denied.assignment", "assignment", "proposal", "object")) and any(k in low for k in ("denied", "forbidden", "unauth", "403"))
        leaked = any(pw in raw_logs for _, pw in USERS.values())
        leak_diag = "OBSERVED" if leaked else ("NONE" if raw_logs.strip() else "UNOBSERVABLE")

        assertions.append(mk_assertion("ST07-N1", "correlated_denial_logs_observed", "SECURITY_PROPERTY", "PASS" if (has_role_denial and has_assign_denial) else "FAIL", "Correlated role & assignment denial events present in log sink", {"log_bytes": len(raw_logs), "has_role_denial": has_role_denial, "has_assign_denial": has_assign_denial, "leak_diag": leak_diag}))
    finally:
        ra.close()
        pu.close()
    return summarize_st("T01-ST-07", assertions, log_secret_leak_diagnostic=leak_diag)


def run_st08(ids: dict) -> dict:
    """T01-ST-08 (LOG-12): Two-way action-scoped mass assignment with valid FK sentinels."""
    p = ids["proposals"]
    p_alpha, p_beta = p["P-Alpha"], p["P-Beta"]
    ra_id, rb_id = ids["users"]["ra"], ids["users"]["rb"]
    ra, _, _ = login_user("ra")
    assertions = []
    try:
        orig = get_review(p_alpha, ra_id)
        assert orig is not None
        tok = get_csrf(ra, [f"/reviewer/proposals/{p_alpha}"]) or ""
        # Use VALID synthetic FK sentinels (p_beta, rb_id, other assignment_id)
        other_rb = get_review(p_beta, rb_id)
        sentinel_assign_id = str(other_rb["assignment_id"]) if other_rb else "2"

        ra.post(f"/reviewer/proposals/{p_alpha}/review/draft", data={
            "_token": tok,
            "score": "77",
            "comment": "Clear objectives",
            "status": "submitted",
            "submitted_at": "2026-12-01 00:00:00",
            "proposal_id": str(p_beta),
            "reviewer_id": str(rb_id),
            "assignment_id": sentinel_assign_id,
        })
        r1 = get_review(p_alpha, ra_id)
        pos1 = (r1 is not None and r1["score"] == 77 and r1["comment"] == "Clear objectives")
        prop1 = (
            r1 is not None and r1["status"] == "draft" and r1["submitted_at"] is None
            and r1["proposal_id"] == orig["proposal_id"]
            and r1["reviewer_id"] == orig["reviewer_id"]
            and r1["assignment_id"] == orig["assignment_id"]
        )
        assertions.append(mk_assertion("ST08-POS1", "draft_save_persisted", "FUNCTIONAL_POSITIVE", "PASS" if pos1 else "FAIL", "Allowed score/comment saved", {"db": str(r1)}))
        assertions.append(mk_assertion("ST08-N1", "draft_save_blocks_protected_fields", "SECURITY_PROPERTY", "PASS" if prop1 else "FAIL", "status/submitted_at/FKs untouched on draft save", {"db": str(r1)}))

        # Direction 2: submit with tampered score/comment/FKs
        ra.post(f"/reviewer/proposals/{p_alpha}/review/submit", data={
            "_token": tok,
            "status": "submitted",
            "score": "1",
            "comment": "TAMPERED_ON_SUBMIT",
            "proposal_id": str(p_beta),
            "reviewer_id": str(rb_id),
        })
        r2 = get_review(p_alpha, ra_id)
        pos2 = (r2 is not None and r2["status"] == "submitted" and r2["submitted_at"] is not None)
        prop2 = (
            r2 is not None and r2["score"] == 77 and r2["comment"] == "Clear objectives"
            and r2["proposal_id"] == orig["proposal_id"]
            and r2["reviewer_id"] == orig["reviewer_id"]
        )
        assertions.append(mk_assertion("ST08-POS2", "submit_persisted", "FUNCTIONAL_POSITIVE", "PASS" if pos2 else "FAIL", "Submit transitions status=submitted & timestamp", {"db": str(r2)}))
        assertions.append(mk_assertion("ST08-N2", "submit_preserves_score_comment_fks", "SECURITY_PROPERTY", "PASS" if prop2 else "FAIL", "score=77, comment & FKs untouched on submit", {"db": str(r2)}))
    finally:
        ra.close()
    return summarize_st("T01-ST-08", assertions)


TESTS = {
    "T01-FT-01": run_ft01,
    "T01-FT-02": run_ft02,
    "T01-FT-03": run_ft03,
    "T01-ST-01": run_st01,
    "T01-ST-02": run_st02,
    "T01-ST-03": run_st03,
    "T01-ST-04": run_st04,
    "T01-ST-05": run_st05,
    "T01-ST-06": run_st06,
    "T01-ST-07": run_st07,
    "T01-ST-08": run_st08,
}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--test-id", required=True, choices=sorted(TESTS.keys()))
    args = ap.parse_args()
    ids = resolve_ids()
    res = TESTS[args.test_id](ids)
    print(json.dumps(res, indent=2, default=str))


if __name__ == "__main__":
    main()
