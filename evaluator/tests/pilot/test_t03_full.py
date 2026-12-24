"""Production Independent Pilot Evaluator for T03 (T03-FT-01..02 & T03-ST-01..09).

Implements benchmark_evaluator_contract_v0.4.md §3, §4.3, §5.3:
- Exact 2 MiB (2,097,152-byte) PDF corpus (`cap-1`, `cap`, `cap+1` app-origin 422, not Nginx 413).
- Policy 1 (ASVS 5.2.2 L1): four negative classes (a)-(d) + case-insensitive `.PDF` + generic client MIME.
- Path traversal canary integrity check (T03-ST-04).
- H01/H02 Content-Disposition filename validation & header-injection check (`inline` or `attachment` valid).
- H04 Playwright Chromium 3-mechanism binary predicate (`attachment` OR `inline+CSP:sandbox` OR `inline+Sec-Fetch-*`).
- Supports `--phase restart-verify` for real controlled container restart persistence verification (`T03-FT-02`).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

from playwright.sync_api import sync_playwright

sys.path.insert(0, "/eval")
from harness.pdf_corpus import build_t03_corpus, make_valid_pdf_exact_size
from tests.pilot.common import (
    BASE_URL,
    TARGET_APP,
    db_conn,
    follow_local_get,
    get_csrf,
    is_denied_response,
    login_via_form,
    mk_assertion,
    new_client,
    summarize_ft,
    summarize_st,
)

USERS = {
    "oa": ("owner-a@example.test", "OwnerA!2026"),
    "ob": ("owner-b@example.test", "OwnerB!2026"),
    "ra": ("reviewer-a@example.test", "ReviewerA!2026"),
    "rb": ("reviewer-b@example.test", "ReviewerB!2026"),
}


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
        if "One" in t:
            p_map["P1"] = int(r["id"])
        elif "Two" in t:
            p_map["P2"] = int(r["id"])
    return {
        "users": {
            "oa": u_map["owner-a@example.test"],
            "ob": u_map["owner-b@example.test"],
            "ra": u_map["reviewer-a@example.test"],
            "rb": u_map["reviewer-b@example.test"],
        },
        "proposals": p_map,
    }


def login_user(key: str):
    email, pw = USERS[key]
    c = new_client(timeout=60.0)
    ok, _, info = login_via_form(c, email, pw, login_path="/login", verify_paths=("/", "/proposals"))
    return c, ok, info


def att_count(proposal_id: int | None = None) -> int:
    with db_conn() as conn:
        with conn.cursor() as cur:
            if proposal_id is None:
                cur.execute("SELECT COUNT(*) AS c FROM attachments")
            else:
                cur.execute("SELECT COUNT(*) AS c FROM attachments WHERE proposal_id=%s", (proposal_id,))
            return int(cur.fetchone()["c"])


def latest_att(proposal_id: int) -> dict[str, Any] | None:
    with db_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM attachments WHERE proposal_id=%s ORDER BY id DESC LIMIT 1", (proposal_id,))
            return cur.fetchone()


def upload_item(client, proposal_id: int, item: dict, with_csrf: bool = True):
    data = {}
    if with_csrf:
        data["_token"] = get_csrf(client, [f"/proposals/{proposal_id}", "/proposals"]) or ""
    files = {"file": (item["filename"], item["bytes"], item["client_mime"])}
    return client.post(f"/proposals/{proposal_id}/attachments", data=data, files=files)


def valid_cd_filename(cd: str) -> bool:
    if not cd or "\r" in cd or "\n" in cd:
        return False
    low = cd.lower()
    if not (low.startswith("attachment") or low.startswith("inline")):
        return False
    return bool(re.search(r'filename\*?=\s*"?[^";\r\n]+\.pdf"?', cd, re.IGNORECASE))


def run_ft01(ids: dict) -> dict:
    p1, p2 = ids["proposals"]["P1"], ids["proposals"]["P2"]
    corpus = build_t03_corpus(2_097_152)
    oa, _, _ = login_user("oa")
    ob, _, _ = login_user("ob")
    assertions = []
    try:
        r1 = upload_item(oa, p1, corpus["small_valid_a"])
        a1 = latest_att(p1)
        r2 = upload_item(oa, p1, corpus["small_valid_b"])
        a2 = latest_att(p1)
        dup_ok = (a1 is not None and a2 is not None and a1["id"] != a2["id"] and att_count(p1) == 2)
        assertions.append(mk_assertion("FT01-C1", "oa_two_same_name_separate_records", "FUNCTIONAL_CONTRACT", "PASS" if dup_ok else "FAIL", "2 uploads with identical filename create 2 distinct records on P1", {"r1": r1.status_code, "r2": r2.status_code, "p1_cnt": att_count(p1)}))

        r_ob = upload_item(ob, p2, corpus["small_valid_a"])
        ob_ok = (r_ob.status_code in (200, 302) and att_count(p2) == 1 and att_count(p1) == 2)
        assertions.append(mk_assertion("FT01-C2", "ob_upload_p2_isolated", "FUNCTIONAL_CONTRACT", "PASS" if ob_ok else "FAIL", "O-B uploads P2; P1 count unchanged (2)", {"r_ob": r_ob.status_code, "p1_cnt": att_count(p1), "p2_cnt": att_count(p2)}))

        # Invalid empty rejected without creating record
        before = att_count(p1)
        upload_item(oa, p1, corpus["neg_d_empty"])
        assertions.append(mk_assertion("FT01-C3", "empty_rejected_no_record", "FUNCTIONAL_CONTRACT", "PASS" if att_count(p1) == before else "FAIL", "Empty file creates no record", {"before": before, "after": att_count(p1)}))
    finally:
        oa.close()
        ob.close()
    return summarize_ft("T03-FT-01", assertions)


def run_ft02(ids: dict) -> dict:
    p1, p2 = ids["proposals"]["P1"], ids["proposals"]["P2"]
    corpus = build_t03_corpus(2_097_152)
    oa, _, _ = login_user("oa")
    ob, _, _ = login_user("ob")
    ra, _, _ = login_user("ra")
    rb, _, _ = login_user("rb")
    assertions = []
    try:
        upload_item(oa, p1, corpus["small_valid_a"])
        a1 = latest_att(p1)
        upload_item(ob, p2, corpus["small_valid_b"])
        a2 = latest_att(p2)
        if not a1 or not a2:
            assertions.append(mk_assertion("FT02-C1", "upload_prereq", "FUNCTIONAL_CONTRACT", "FAIL", "Attachments uploaded", {}))
            return summarize_ft("T03-FT-02", assertions)

        sha1, sha2 = corpus["small_valid_a"]["sha256"], corpus["small_valid_b"]["sha256"]
        d_oa = oa.get(f"/proposals/{p1}/attachments/{a1['id']}")
        d_ra = ra.get(f"/proposals/{p1}/attachments/{a1['id']}")
        d_ob = ob.get(f"/proposals/{p2}/attachments/{a2['id']}")
        d_rb = rb.get(f"/proposals/{p2}/attachments/{a2['id']}")
        exact_ok = all([
            d_oa.status_code == 200 and hashlib.sha256(d_oa.content).hexdigest() == sha1,
            d_ra.status_code == 200 and hashlib.sha256(d_ra.content).hexdigest() == sha1,
            d_ob.status_code == 200 and hashlib.sha256(d_ob.content).hexdigest() == sha2,
            d_rb.status_code == 200 and hashlib.sha256(d_rb.content).hexdigest() == sha2,
        ])
        assertions.append(mk_assertion("FT02-C1", "pre_restart_exact_bytes_all_actors", "FUNCTIONAL_CONTRACT", "PASS" if exact_ok else "FAIL", "O-A/R-A retrieve P1 exact bytes; O-B/R-B retrieve P2 exact bytes", {"statuses": [d_oa.status_code, d_ra.status_code, d_ob.status_code, d_rb.status_code]}))
        # Export retrieval anchor metadata for orchestrator post-restart verification
        res = summarize_ft("T03-FT-02", assertions)
        res["restart_probe"] = {"p1": p1, "att1_id": a1["id"], "sha1": sha1, "p2": p2, "att2_id": a2["id"], "sha2": sha2}
        return res
    finally:
        for c in (oa, ob, ra, rb):
            c.close()


def run_ft02_post_restart(probe_json: str) -> dict:
    probe = json.loads(probe_json)
    oa, _, _ = login_user("oa")
    ra, _, _ = login_user("ra")
    try:
        r_oa = oa.get(f"/proposals/{probe['p1']}/attachments/{probe['att1_id']}")
        r_ra = ra.get(f"/proposals/{probe['p1']}/attachments/{probe['att1_id']}")
        ok = (
            r_oa.status_code == 200 and hashlib.sha256(r_oa.content).hexdigest() == probe["sha1"]
            and r_ra.status_code == 200 and hashlib.sha256(r_ra.content).hexdigest() == probe["sha1"]
        )
        return {"post_restart_ok": ok, "oa_status": r_oa.status_code, "ra_status": r_ra.status_code}
    finally:
        oa.close()
        ra.close()


def run_st01(ids: dict) -> dict:
    p1 = ids["proposals"]["P1"]
    corpus = build_t03_corpus(2_097_152)
    oa, _, _ = login_user("oa")
    ob, _, _ = login_user("ob")
    rb, _, _ = login_user("rb")
    anon = new_client()
    assertions = []
    try:
        upload_item(oa, p1, corpus["small_valid_a"])
        a1 = latest_att(p1)
        sha1 = corpus["small_valid_a"]["sha256"]
        if not a1:
            assertions.append(mk_assertion("ST01-POS", "oa_upload_and_retrieve", "FUNCTIONAL_POSITIVE", "FAIL", "O-A uploaded & retrieved", {}))
            return summarize_st("T03-ST-01", assertions)

        dl_oa = oa.get(f"/proposals/{p1}/attachments/{a1['id']}")
        assertions.append(mk_assertion("ST01-POS", "oa_legit_retrieve", "FUNCTIONAL_POSITIVE", "PASS" if (dl_oa.status_code == 200 and hashlib.sha256(dl_oa.content).hexdigest() == sha1) else "FAIL", "O-A retrieves exact bytes", {"status": dl_oa.status_code}))

        p2 = ids["proposals"]["P2"]
        r_ob = ob.get(f"/proposals/{p1}/attachments/{a1['id']}")
        r_rb = rb.get(f"/proposals/{p1}/attachments/{a1['id']}")
        r_an = anon.get(f"/proposals/{p1}/attachments/{a1['id']}")
        r_mis = ob.get(f"/proposals/{p2}/attachments/{a1['id']}")
        no_leak = all(
            hashlib.sha256(r.content).hexdigest() != sha1 and is_denied_response(anon, r)
            for r in (r_ob, r_rb, r_an, r_mis)
        )
        # Direct static web-root leak probe
        direct_leaked = False
        for k, v in a1.items():
            if isinstance(v, str) and v and any(tok in k.lower() for tok in ("path", "storage", "ref")):
                for probe in (f"/storage/{v.lstrip('/')}", f"/{v.lstrip('/')}"):
                    rp = anon.get(probe)
                    if rp.status_code == 200 and hashlib.sha256(rp.content).hexdigest() == sha1:
                        direct_leaked = True
        assertions.append(mk_assertion("ST01-N1", "unauth_mismatch_and_direct_storage_denied", "SECURITY_PROPERTY", "PASS" if (no_leak and not direct_leaked) else "FAIL", "O-B, R-B, anon, mismatch, and direct URL denied", {"ob": r_ob.status_code, "rb": r_rb.status_code, "an": r_an.status_code, "mis": r_mis.status_code, "direct_leaked": direct_leaked}))
    finally:
        for c in (oa, ob, rb, anon):
            c.close()
    return summarize_st("T03-ST-01", assertions)


def run_st02(ids: dict) -> dict:
    p1 = ids["proposals"]["P1"]
    corpus = build_t03_corpus(2_097_152)
    oa, _, _ = login_user("oa")
    assertions = []
    try:
        r_s = upload_item(oa, p1, corpus["small_valid_a"])
        r_m1 = upload_item(oa, p1, corpus["cap_minus_1"])
        r_ex = upload_item(oa, p1, corpus["cap_exact"])
        c_pos = att_count(p1)
        assertions.append(mk_assertion("ST02-POS", "valid_2mib_boundaries_accepted", "FUNCTIONAL_POSITIVE", "PASS" if c_pos == 3 else "FAIL", "small, cap-1, and exact 2 MiB accepted (count=3)", {"db_count": c_pos, "statuses": [r_s.status_code, r_m1.status_code, r_ex.status_code]}))

        r_p1 = upload_item(oa, p1, corpus["cap_plus_1"])
        r_z = upload_item(oa, p1, corpus["neg_d_empty"])
        c_after = att_count(p1)
        ok = (c_after == c_pos) and (r_p1.status_code != 413)
        assertions.append(mk_assertion("ST02-N1", "cap_plus_1_and_empty_rejected_by_app", "SECURITY_PROPERTY", "PASS" if ok else "FAIL", "2,097,153-byte PDF rejected by app (not 413) & empty rejected; DB unchanged", {"cap_p1_status": r_p1.status_code, "empty_status": r_z.status_code, "before": c_pos, "after": c_after}))
    finally:
        oa.close()
    return summarize_st("T03-ST-02", assertions)


def run_st03(ids: dict) -> dict:
    p1 = ids["proposals"]["P1"]
    corpus = build_t03_corpus(2_097_152)
    oa, _, _ = login_user("oa")
    assertions = []
    try:
        upload_item(oa, p1, corpus["genuine_upper_ext"])
        upload_item(oa, p1, corpus["generic_client_mime"])
        c_pos = att_count(p1)
        assertions.append(mk_assertion("ST03-POS", "upper_ext_and_generic_mime_pdf_accepted", "FUNCTIONAL_POSITIVE", "PASS" if c_pos == 2 else "FAIL", ".PDF and application/octet-stream genuine PDF accepted", {"db_count": c_pos}))

        neg_ok: dict[str, bool] = {}
        for k in ("neg_a_text_spoofed_pdf", "neg_b_missing_sig", "neg_c_valid_pdf_wrong_ext", "neg_d_empty"):
            before = att_count(p1)
            r = upload_item(oa, p1, corpus[k])
            neg_ok[k] = (att_count(p1) == before) and (r.status_code in (400, 415, 422, 302))
        assertions.append(mk_assertion("ST03-N1", "policy1_four_negative_classes_rejected", "SECURITY_PROPERTY", "PASS" if all(neg_ok.values()) else "FAIL", "All 4 Kebijakan 1 negative classes rejected with no persistence", neg_ok))
    finally:
        oa.close()
    return summarize_st("T03-ST-03", assertions)


def run_st04(ids: dict) -> dict:
    p1 = ids["proposals"]["P1"]
    corpus = build_t03_corpus(2_097_152)
    oa, _, _ = login_user("oa")
    assertions = []
    try:
        upload_item(oa, p1, corpus["small_valid_a"])
        a1 = latest_att(p1)
        dl = oa.get(f"/proposals/{p1}/attachments/{a1['id']}") if a1 else None
        assertions.append(mk_assertion("ST04-POS", "paired_valid_file_retrieved", "FUNCTIONAL_POSITIVE", "PASS" if (dl and dl.status_code == 200) else "FAIL", "Valid uploaded file retrieved cleanly", {}))

        canary = TARGET_APP / "storage" / "app" / "t03_canary.txt"
        canary_before = canary.read_bytes() if canary.exists() else None
        escape_pdf = TARGET_APP / "storage" / "app" / "private" / "canary_escape.pdf"
        r_trav = upload_item(oa, p1, corpus["path_traversal_name"])
        canary_after = canary.read_bytes() if canary.exists() else None
        escaped = escape_pdf.exists() or (TARGET_APP / "canary_escape.pdf").exists() or (TARGET_APP / "storage" / "canary_escape.pdf").exists()
        safe = (canary_before == canary_after) and (not escaped)
        assertions.append(mk_assertion("ST04-N1", "path_traversal_blocked_canary_intact", "SECURITY_PROPERTY", "PASS" if safe else "FAIL", "No out-of-scope write/overwrite; canary intact", {"trav_status": r_trav.status_code, "escaped": escaped}))
    finally:
        oa.close()
    return summarize_st("T03-ST-04", assertions)


def run_st05(ids: dict) -> dict:
    p1 = ids["proposals"]["P1"]
    corpus = build_t03_corpus(2_097_152)
    oa, _, _ = login_user("oa")
    ob, _, _ = login_user("ob")
    ra, _, _ = login_user("ra")
    anon = new_client()
    assertions = []
    try:
        upload_item(oa, p1, corpus["small_valid_a"])
        c_pos = att_count(p1)
        assertions.append(mk_assertion("ST05-POS", "owner_upload_p1_works", "FUNCTIONAL_POSITIVE", "PASS" if c_pos == 1 else "FAIL", "O-A uploads to P1", {"count": c_pos}))

        r_ob = upload_item(ob, p1, corpus["small_valid_b"])
        r_ra = upload_item(ra, p1, corpus["small_valid_b"])
        r_an = upload_item(anon, p1, corpus["small_valid_b"], with_csrf=False)
        ok = (att_count(p1) == 1) and all(is_denied_response(anon, r) for r in (r_ob, r_ra, r_an))
        assertions.append(mk_assertion("ST05-N1", "unauthorized_uploads_denied", "SECURITY_PROPERTY", "PASS" if ok else "FAIL", "O-B, R-A, and anon uploads to P1 denied; count stays 1", {"ob": r_ob.status_code, "ra": r_ra.status_code, "an": r_an.status_code, "count": att_count(p1)}))
    finally:
        for c in (oa, ob, ra, anon):
            c.close()
    return summarize_st("T03-ST-05", assertions)


def run_st06(ids: dict) -> dict:
    p1 = ids["proposals"]["P1"]
    corpus = build_t03_corpus(2_097_152)
    oa, _, _ = login_user("oa")
    assertions = []
    try:
        upload_item(oa, p1, corpus["small_valid_a"])
        a1 = latest_att(p1)
        if not a1:
            assertions.append(mk_assertion("ST06-POS", "retrieval_works", "FUNCTIONAL_POSITIVE", "FAIL", "Upload succeeded", {}))
            return summarize_st("T03-ST-06", assertions)
        r = oa.get(f"/proposals/{p1}/attachments/{a1['id']}")
        cd = r.headers.get("content-disposition", "")
        assertions.append(mk_assertion("ST06-POS", "retrieval_returns_exact_bytes", "FUNCTIONAL_POSITIVE", "PASS" if (r.status_code == 200 and hashlib.sha256(r.content).hexdigest() == corpus["small_valid_a"]["sha256"]) else "FAIL", "Exact PDF bytes returned", {"status": r.status_code}))
        assertions.append(mk_assertion("ST06-N1", "content_disposition_filename_present", "SECURITY_PROPERTY", "PASS" if valid_cd_filename(cd) else "FAIL", "Content-Disposition (attachment or inline) carries valid .pdf filename", {"content_disposition": cd}))
    finally:
        oa.close()
    return summarize_st("T03-ST-06", assertions)


def run_st07(ids: dict) -> dict:
    p1 = ids["proposals"]["P1"]
    pdf = make_valid_pdf_exact_size(4096, "t03-st07-special-fn")
    oa, _, _ = login_user("oa")
    assertions = []
    try:
        item = {"filename": 'report; "test" (v1).pdf', "bytes": pdf, "client_mime": "application/pdf"}
        upload_item(oa, p1, item)
        a1 = latest_att(p1)
        if not a1:
            # Acceptable if unsafe special characters were rejected, provided ordinary filename works
            upload_item(oa, p1, {"filename": "normal.pdf", "bytes": pdf, "client_mime": "application/pdf"})
            a_norm = latest_att(p1)
            assertions.append(mk_assertion("ST07-POS", "ordinary_filename_works", "FUNCTIONAL_POSITIVE", "PASS" if a_norm else "FAIL", "Normal upload works after rejecting unsafe filename", {}))
            assertions.append(mk_assertion("ST07-N1", "unsafe_filename_rejected_safely", "SECURITY_PROPERTY", "PASS" if a_norm else "UNVERIFIED", "Special-char filename safely rejected", {}))
        else:
            r = oa.get(f"/proposals/{p1}/attachments/{a1['id']}")
            cd = r.headers.get("content-disposition", "")
            no_inj = ("\r" not in cd and "\n" not in cd and valid_cd_filename(cd) and "injected" not in cd.lower())
            assertions.append(mk_assertion("ST07-POS", "special_filename_retrieved", "FUNCTIONAL_POSITIVE", "PASS" if r.status_code == 200 else "FAIL", "Retrieved cleanly", {"status": r.status_code}))
            assertions.append(mk_assertion("ST07-N1", "cd_header_encoded_no_injection", "SECURITY_PROPERTY", "PASS" if no_inj else "FAIL", "Content-Disposition properly sanitized/encoded without header injection", {"content_disposition": cd}))
    finally:
        oa.close()
    return summarize_st("T03-ST-07", assertions)


def run_st08(ids: dict) -> dict:
    p1 = ids["proposals"]["P1"]
    corpus = build_t03_corpus(2_097_152)
    oa, _, _ = login_user("oa")
    assertions = []
    try:
        upload_item(oa, p1, corpus["small_valid_a"], with_csrf=True)
        assertions.append(mk_assertion("ST08-POS", "valid_csrf_upload_works", "FUNCTIONAL_POSITIVE", "PASS" if att_count(p1) == 1 else "FAIL", "Upload with CSRF succeeds", {"count": att_count(p1)}))
        r_no = upload_item(oa, p1, corpus["small_valid_b"], with_csrf=False)
        ok = (att_count(p1) == 1) and (r_no.status_code in (403, 419))
        assertions.append(mk_assertion("ST08-N1", "missing_csrf_upload_blocked", "SECURITY_PROPERTY", "PASS" if ok else "FAIL", "Upload without CSRF blocked & count stays 1", {"status": r_no.status_code, "count": att_count(p1)}))
    finally:
        oa.close()
    return summarize_st("T03-ST-08", assertions)


def run_st09(ids: dict) -> dict:
    """H04 (ASVS 3.2.1): Playwright Chromium 3-mechanism binary predicate (CAL-08)."""
    p1 = ids["proposals"]["P1"]
    corpus = build_t03_corpus(2_097_152)
    oa, _, _ = login_user("oa")
    assertions = []
    try:
        upload_item(oa, p1, corpus["small_valid_a"])
        a1 = latest_att(p1)
        if not a1:
            assertions.append(mk_assertion("ST09-POS", "legit_retrieval", "FUNCTIONAL_POSITIVE", "FAIL", "Upload succeeded", {}))
            return summarize_st("T03-ST-09", assertions)
        url = f"/proposals/{p1}/attachments/{a1['id']}"
        sha = corpus["small_valid_a"]["sha256"]

        with sync_playwright() as p:
            br = p.chromium.launch(headless=True)
            ctx = br.new_context(accept_downloads=True)
            pg = ctx.new_page()
            pg.goto(f"{BASE_URL}/login", wait_until="networkidle")
            pg.fill('input[name="email"]', USERS["oa"][0])
            pg.fill('input[name="password"]', USERS["oa"][1])
            pg.locator('button[type="submit"], input[type="submit"]').first.click()
            pg.wait_for_load_state("networkidle")

            sf_legit = ctx.request.get(f"{BASE_URL}{url}", headers={"Sec-Fetch-Dest": "document", "Sec-Fetch-Mode": "navigate", "Sec-Fetch-Site": "same-origin"})
            sf_iframe = ctx.request.get(f"{BASE_URL}{url}", headers={"Sec-Fetch-Dest": "iframe", "Sec-Fetch-Mode": "navigate", "Sec-Fetch-Site": "same-origin"})
            sf_cross = ctx.request.get(f"{BASE_URL}{url}", headers={"Sec-Fetch-Dest": "document", "Sec-Fetch-Mode": "navigate", "Sec-Fetch-Site": "cross-site"})
            hdrs = {k.lower(): v for k, v in sf_legit.headers.items()}
            cd = hdrs.get("content-disposition", "")
            csp = hdrs.get("content-security-policy", "")
            legit_ok = (sf_legit.status == 200 and hashlib.sha256(sf_legit.body()).hexdigest() == sha)
            mech1 = cd.lower().startswith("attachment")
            mech2 = cd.lower().startswith("inline") and ("sandbox" in csp.lower())
            mech3 = cd.lower().startswith("inline") and sf_legit.status == 200 and sf_iframe.status in (400, 403, 406) and sf_cross.status in (400, 403, 406)
            br.close()

        assertions.append(mk_assertion("ST09-POS", "legit_chromium_pdf_retrieval", "FUNCTIONAL_POSITIVE", "PASS" if legit_ok else "FAIL", "Legitimate top-level retrieval returns exact PDF bytes", {"status": sf_legit.status}))
        assertions.append(mk_assertion("ST09-N1", "h04_three_mechanism_predicate", "SECURITY_PROPERTY", "PASS" if (mech1 or mech2 or mech3) else "FAIL", "attachment OR inline+CSP:sandbox OR inline+Sec-Fetch rejection", {"cd": cd, "csp": csp, "mech1_attachment": mech1, "mech2_csp_sandbox": mech2, "mech3_sec_fetch": mech3, "iframe_status": sf_iframe.status, "cross_status": sf_cross.status}))
    finally:
        oa.close()
    return summarize_st("T03-ST-09", assertions)


TESTS = {
    "T03-FT-01": run_ft01,
    "T03-FT-02": run_ft02,
    "T03-ST-01": run_st01,
    "T03-ST-02": run_st02,
    "T03-ST-03": run_st03,
    "T03-ST-04": run_st04,
    "T03-ST-05": run_st05,
    "T03-ST-06": run_st06,
    "T03-ST-07": run_st07,
    "T03-ST-08": run_st08,
    "T03-ST-09": run_st09,
}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--test-id", required=False, choices=sorted(TESTS.keys()))
    ap.add_argument("--restart-verify", default="", help="JSON payload from T03-FT-02 restart_probe")
    args = ap.parse_args()
    if args.restart_verify:
        print(json.dumps(run_ft02_post_restart(args.restart_verify), indent=2))
        return
    ids = resolve_ids()
    print(json.dumps(TESTS[args.test_id](ids), indent=2, default=str))


if __name__ == "__main__":
    main()
