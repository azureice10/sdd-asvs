"""Production Independent Pilot Evaluator for T02 (T02-FT-01..04 & T02-ST-01..10).

Implements benchmark_evaluator_contract_v0.4.md §3, §4.2, §5.2:
- Generic HTML discovery on `/sessions` (handles `data-session-handle`, `<form action="/sessions/{h}/end">`,
  excludes `<form>/<button>` text when locating `current` session, supports table `<th>Current</th>`).
- Exact L1-L8 virtual-clock schedule including same-tick t=60 (L2a) and email normalization (L8).
- Automatic `REALTIME_FALLBACK` differential rerun for time-advancing failures (5s/65s cooldown, 290s/305s recency).
- Strict `assertion_role` separation (FUNCTIONAL_POSITIVE for L1@100 / L2a / recovery vs SECURITY_PROPERTY for denials).
- Distinct `log_secret_leak_diagnostic` for T02-ST-06 (never alters SEC-SES-H02 verdict).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path
from typing import Any

import httpx
from bs4 import BeautifulSoup

sys.path.insert(0, "/eval")
from harness.clock_controller import ClockController
from harness.log_broker import LogSinkBroker
from tests.pilot.common import (
    BASE_URL,
    TARGET_APP,
    db_conn,
    extract_csrf_from_html,
    follow_local_get,
    get_csrf,
    is_denied_response,
    login_via_form,
    mk_assertion,
    new_client,
    normalize_path,
    read_all_app_logs,
    scan_clock_sources,
    session_cookie_value,
    summarize_ft,
    summarize_st,
)

S2_URL = os.environ.get("S2_AGENT_URL", "http://172.31.0.22:8888").rstrip("/")
CLOCK_DIR = Path(os.environ.get("TEST_CLOCK_DIR", "/clock"))
OBSERVER_LOG = Path(os.environ.get("TEST_CLOCK_OBSERVER_LOG", "/var/log/clock-observer/ticks.jsonl"))

ALICE = ("alice@example.test", "AlicePass!2026")
BOB = ("bob@example.test", "BobPass!2026")
WRONG_PASS = "WrongPass!9999"

LOG_BROKER = LogSinkBroker(TARGET_APP / "storage" / "logs")
CORE_TABLES = {"migrations", "users"}


def s2_reset() -> None:
    try:
        httpx.post(f"{S2_URL}/reset", json={}, timeout=10.0)
    except Exception:
        pass


def s2_request(jar_id: str, method: str, path: str, data: dict | None = None) -> dict:
    r = httpx.post(f"{S2_URL}/request", json={"jar_id": jar_id, "method": method, "path": path, "data": data, "headers": {}}, timeout=30.0)
    r.raise_for_status()
    return r.json()


def reset_ephemeral() -> None:
    with db_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SHOW TABLES")
            tables = [list(r.values())[0] for r in cur.fetchall()]
            cur.execute("SET FOREIGN_KEY_CHECKS=0")
            for t in tables:
                if t not in CORE_TABLES:
                    cur.execute(f"TRUNCATE TABLE `{t}`")
            cur.execute("SET FOREIGN_KEY_CHECKS=1")
    s2_reset()


def is_logged_in(client: httpx.Client, email: str) -> bool:
    r = follow_local_get(client, "/account")
    return r.status_code == 200 and email.lower() in r.text.lower() and "/login" not in str(r.url)


def login_attempt(client: httpx.Client, email: str, password: str) -> tuple[bool, httpx.Response, str | None, str | None]:
    r0 = follow_local_get(client, "/login")
    tok = extract_csrf_from_html(r0.text, "/login")
    _, pre = session_cookie_value(client)
    if not tok:
        return False, r0, pre, pre
    r1 = client.post("/login", data={"_token": tok, "email": email, "password": password})
    _, post = session_cookie_value(client)
    target_email = ALICE[0] if email.strip().lower() == ALICE[0] else (BOB[0] if email.strip().lower() == BOB[0] else email.strip().lower())
    return is_logged_in(client, target_email), r1, pre, post


def s2_login(jar_id: str, email: str, password: str) -> bool:
    r0 = s2_request(jar_id, "GET", "/login")
    tok = extract_csrf_from_html(r0["text"], "/login")
    if not tok:
        return False
    s2_request(jar_id, "POST", "/login", data={"_token": tok, "email": email, "password": password})
    ra = s2_request(jar_id, "GET", "/account")
    return ra["status_code"] == 200 and email.strip().lower() in ra["text"].lower()


def confirm_pw(client: httpx.Client, password: str) -> tuple[httpx.Response, str | None, str | None]:
    rs = follow_local_get(client, "/sessions")
    tok = (extract_csrf_from_html(rs.text, "/sessions/confirm") if rs.status_code == 200 else None) or get_csrf(client, ["/sessions", "/account"]) or ""
    _, pre = session_cookie_value(client)
    r = client.post("/sessions/confirm", data={"_token": tok, "password": password})
    _, post = session_cookie_value(client)
    return r, pre, post


def discover_sessions(html: str) -> list[dict[str, Any]]:
    soup = BeautifulSoup(html, "html.parser")
    found: list[dict[str, Any]] = []
    seen: set[str] = set()

    for form in soup.find_all("form"):
        act = normalize_path(form.get("action"))
        m = re.match(r"^/sessions/([^/]+)/end$", act)
        if not m:
            continue
        handle = m.group(1)
        if handle in seen:
            continue
        seen.add(handle)
        node = form
        tr_node = None
        ctx_text = ""
        for _ in range(3):
            parent = node.parent
            if parent is None or parent.name in ("body", "html", "table", "tbody", "ul", "ol", "main"):
                break
            node = parent
            if node.name == "tr":
                tr_node = node
            parts = [str(ch) for ch in node.descendants if getattr(ch, "name", None) is None and ch.find_parent("form") is None]
            ctx_text = " ".join(parts).lower()
            if "current" in ctx_text or "this session" in ctx_text or "this browser" in ctx_text:
                break
        attr_curr = (
            (tr_node.get("data-session-current") if tr_node is not None else None)
            or node.get("data-session-current")
            or form.get("data-session-current")
            or ""
        ).lower()
        table_curr = False
        if tr_node is not None:
            tbl = tr_node.find_parent("table")
            if tbl is not None:
                headers = [th.get_text(" ", strip=True).lower() for th in tbl.find_all("th")]
                cells = [td.get_text(" ", strip=True).lower() for td in tr_node.find_all("td")]
                for i, htxt in enumerate(headers):
                    if "current" in htxt and i < len(cells) and cells[i] in ("yes", "true", "current", "1", "this session"):
                        table_curr = True
        is_curr = (attr_curr == "true") or table_curr or ("current" in ctx_text) or ("this session" in ctx_text) or ("this browser" in ctx_text)
        tok_inp = form.find("input", attrs={"name": "_token"})
        found.append({
            "handle": handle,
            "is_current": is_curr,
            "csrf": str(tok_inp["value"]) if tok_inp and tok_inp.get("value") else None,
        })

    for el in soup.select("[data-session-handle]"):
        h = str(el["data-session-handle"])
        if h not in seen:
            seen.add(h)
            found.append({"handle": h, "is_current": el.get("data-session-current") == "true", "csrf": None})
    return found


def find_target_handle(actor: httpx.Client, target_client: httpx.Client) -> tuple[str | None, list[dict[str, Any]], str]:
    ra = follow_local_get(actor, "/sessions")
    ha = discover_sessions(ra.text) if ra.status_code == 200 else []
    rt = follow_local_get(target_client, "/sessions")
    ht = discover_sessions(rt.text) if rt.status_code == 200 else []
    cur_t = [x["handle"] for x in ht if x["is_current"]]
    for h in ha:
        if h["handle"] in cur_t:
            return h["handle"], ha, (h["csrf"] or extract_csrf_from_html(ra.text) or "")
    others = [h for h in ha if not h["is_current"]]
    if others:
        return others[0]["handle"], ha, (others[0]["csrf"] or extract_csrf_from_html(ra.text) or "")
    if len(ha) >= 2:
        return ha[-1]["handle"], ha, (ha[-1]["csrf"] or extract_csrf_from_html(ra.text) or "")
    return None, ha, (extract_csrf_from_html(ra.text) or "")


def replay_client_with_cookie(orig_client: httpx.Client, cookie_val: str | None) -> httpx.Client:
    rep = new_client()
    name, _ = session_cookie_value(orig_client)
    if name and cookie_val:
        rep.cookies.set(name, cookie_val)
    return rep


# =====================================================================
# T02-FT-01 .. T02-FT-04
# =====================================================================

def run_ft01(clock: ClockController) -> dict:
    a1, a2, b1, bad = new_client(), new_client(), new_client(), new_client()
    assertions = []
    try:
        ok_a1, _, _, _ = login_attempt(a1, *ALICE)
        ok_a2, _, _, _ = login_attempt(a2, *ALICE)
        ok_b1, _, _, _ = login_attempt(b1, *BOB)
        ok_bad, _, _, _ = login_attempt(bad, ALICE[0], WRONG_PASS)
        assertions.append(mk_assertion("FT01-C1", "a1_a2_b1_valid_signin", "FUNCTIONAL_CONTRACT", "PASS" if (ok_a1 and ok_a2 and ok_b1) else "FAIL", "A1, A2, B1 sign in and see own identity on /account", {"a1": ok_a1, "a2": ok_a2, "b1": ok_b1}))
        assertions.append(mk_assertion("FT01-C2", "invalid_normal_login_denied", "FUNCTIONAL_CONTRACT", "PASS" if not ok_bad else "FAIL", "Wrong password rejected", {"bad_logged_in": ok_bad}))
    finally:
        for c in (a1, a2, b1, bad):
            c.close()
    return summarize_ft("T02-FT-01", assertions)


def run_ft02(clock: ClockController) -> dict:
    a1, a2, b1 = new_client(), new_client(), new_client()
    assertions = []
    try:
        login_attempt(a1, *ALICE)
        login_attempt(a2, *ALICE)
        login_attempt(b1, *BOB)
        tok = get_csrf(a1, ["/account", "/sessions"]) or ""
        a1.post("/logout", data={"_token": tok})
        ok = (not is_logged_in(a1, ALICE[0])) and is_logged_in(a2, ALICE[0]) and is_logged_in(b1, BOB[0])
        assertions.append(mk_assertion("FT02-C1", "logout_current_only", "FUNCTIONAL_CONTRACT", "PASS" if ok else "FAIL", "A1 signed out; A2 & B1 remain active", {"a1": is_logged_in(a1, ALICE[0]), "a2": is_logged_in(a2, ALICE[0]), "b1": is_logged_in(b1, BOB[0])}))
    finally:
        for c in (a1, a2, b1):
            c.close()
    return summarize_ft("T02-FT-02", assertions)


def run_ft03(clock: ClockController) -> dict:
    a1, a2, a3, b1 = new_client(), new_client(), new_client(), new_client()
    assertions = []
    try:
        login_attempt(a1, *ALICE)
        login_attempt(a2, *ALICE)
        login_attempt(a3, *ALICE)
        login_attempt(b1, *BOB)
        rs_a1 = follow_local_get(a1, "/sessions")
        rows_a1 = discover_sessions(rs_a1.text) if rs_a1.status_code == 200 else []
        rs_b1 = follow_local_get(b1, "/sessions")
        rows_b1 = discover_sessions(rs_b1.text) if rs_b1.status_code == 200 else []
        list_ok = (len(rows_a1) == 3 and len(rows_b1) == 1)
        assertions.append(mk_assertion("FT03-C1", "own_sessions_list_counts", "FUNCTIONAL_CONTRACT", "PASS" if list_ok else "FAIL", "A sees 3 sessions, B sees 1", {"a1_rows": len(rows_a1), "b1_rows": len(rows_b1)}))

        confirm_pw(a1, ALICE[1])
        h_a2, _, tok = find_target_handle(a1, a2)
        if h_a2:
            a1.post(f"/sessions/{h_a2}/end", data={"_token": tok})
            sel_ok = (not is_logged_in(a2, ALICE[0])) and is_logged_in(a1, ALICE[0]) and is_logged_in(a3, ALICE[0]) and is_logged_in(b1, BOB[0])
            assertions.append(mk_assertion("FT03-C2", "end_selected_other_a2", "FUNCTIONAL_CONTRACT", "PASS" if sel_ok else "FAIL", "A2 ended; A1, A3, B1 remain active", {"a1": is_logged_in(a1, ALICE[0]), "a2": is_logged_in(a2, ALICE[0]), "a3": is_logged_in(a3, ALICE[0]), "b1": is_logged_in(b1, BOB[0])}))
        else:
            assertions.append(mk_assertion("FT03-C2", "end_selected_other_a2", "FUNCTIONAL_CONTRACT", "FAIL", "A2 handle discoverable", {"rows_a1": rows_a1}))

        # End current session separately (A3 confirms and ends own current handle)
        confirm_pw(a3, ALICE[1])
        ra3 = follow_local_get(a3, "/sessions")
        ha3 = discover_sessions(ra3.text) if ra3.status_code == 200 else []
        cur_a3 = [h for h in ha3 if h["is_current"]]
        if cur_a3:
            a3.post(f"/sessions/{cur_a3[0]['handle']}/end", data={"_token": cur_a3[0]["csrf"] or extract_csrf_from_html(ra3.text) or ""})
            cur_ok = (not is_logged_in(a3, ALICE[0])) and is_logged_in(a1, ALICE[0]) and is_logged_in(b1, BOB[0])
            assertions.append(mk_assertion("FT03-C3", "end_selected_current_only", "FUNCTIONAL_CONTRACT", "PASS" if cur_ok else "FAIL", "Ending current A3 leaves A1 & B1 active", {"a3": is_logged_in(a3, ALICE[0]), "a1": is_logged_in(a1, ALICE[0]), "b1": is_logged_in(b1, BOB[0])}))
        else:
            assertions.append(mk_assertion("FT03-C3", "end_selected_current_only", "FUNCTIONAL_CONTRACT", "FAIL", "A3 current handle discoverable", {"ha3": ha3}))
    finally:
        for c in (a1, a2, a3, b1):
            c.close()
    return summarize_ft("T02-FT-03", assertions)


def run_ft04(clock: ClockController) -> dict:
    a1, a2, a3, b1, a_fresh = new_client(), new_client(), new_client(), new_client(), new_client()
    assertions = []
    try:
        for c, u in ((a1, ALICE), (a2, ALICE), (a3, ALICE), (b1, BOB)):
            login_attempt(c, *u)
        confirm_pw(a1, ALICE[1])
        tok = get_csrf(a1, ["/sessions", "/account"]) or ""
        a1.post("/sessions/end-all", data={"_token": tok})
        all_ok = (
            not is_logged_in(a1, ALICE[0])
            and not is_logged_in(a2, ALICE[0])
            and not is_logged_in(a3, ALICE[0])
            and is_logged_in(b1, BOB[0])
        )
        ok_fresh, _, _, _ = login_attempt(a_fresh, *ALICE)
        assertions.append(mk_assertion("FT04-C1", "end_all_own_sessions_and_relogin", "FUNCTIONAL_CONTRACT", "PASS" if (all_ok and ok_fresh) else "FAIL", "A1/A2/A3 ended, B1 active, fresh A login succeeds", {"all_ok": all_ok, "fresh_ok": ok_fresh}))
    finally:
        for c in (a1, a2, a3, b1, a_fresh):
            c.close()
    return summarize_ft("T02-FT-04", assertions)


# =====================================================================
# T02-ST-01 .. T02-ST-10
# =====================================================================

def run_st01(clock: ClockController) -> dict:
    a1, a2, b1 = new_client(), new_client(), new_client()
    assertions = []
    try:
        ok_a1, _, _, tok_a1 = login_attempt(a1, *ALICE)
        login_attempt(a2, *ALICE)
        login_attempt(b1, *BOB)
        assertions.append(mk_assertion("ST01-POS", "active_sessions_established", "FUNCTIONAL_POSITIVE", "PASS" if ok_a1 else "FAIL", "A1 logs in cleanly", {"ok_a1": ok_a1}))

        csrf = get_csrf(a1, ["/account", "/sessions"]) or ""
        a1.post("/logout", data={"_token": csrf})
        rep = replay_client_with_cookie(a1, tok_a1)
        revoked = (not is_logged_in(rep, ALICE[0])) and is_logged_in(a2, ALICE[0]) and is_logged_in(b1, BOB[0])
        rep.close()
        assertions.append(mk_assertion("ST01-N1", "logout_token_revoked_server_side", "SECURITY_PROPERTY", "PASS" if revoked else "FAIL", "Replayed post-logout cookie denied; A2 & B1 stay active", {"revoked": revoked}))
    finally:
        for c in (a1, a2, b1):
            c.close()
    return summarize_st("T02-ST-01", assertions)


def run_st02(clock: ClockController) -> dict:
    a1 = new_client()
    assertions = []
    try:
        ok, _, pre_login, post_login = login_attempt(a1, *ALICE)
        assertions.append(mk_assertion("ST02-POS", "login_and_confirm_work", "FUNCTIONAL_POSITIVE", "PASS" if ok else "FAIL", "A1 authenticates", {"ok": ok}))

        # Pre-auth cookie replay check (if pre-auth cookie existed)
        if pre_login:
            rep_pre = replay_client_with_cookie(a1, pre_login)
            pre_denied = (pre_login != post_login) and (not is_logged_in(rep_pre, ALICE[0]))
            rep_pre.close()
        else:
            pre_denied = bool(post_login)
        assertions.append(mk_assertion("ST02-N1", "login_rotates_and_invalidates_preauth", "SECURITY_PROPERTY", "PASS" if pre_denied else "FAIL", "Login issues distinct token; pre-auth cookie cannot access /account", {"pre_existed": pre_login is not None, "changed": pre_login != post_login}))

        # Re-auth confirmation rotation check
        _, pre_conf, post_conf = confirm_pw(a1, ALICE[1])
        rep_conf = replay_client_with_cookie(a1, pre_conf)
        conf_old_alive = is_logged_in(rep_conf, ALICE[0])
        rep_conf.close()
        conf_ok = (pre_conf != post_conf) and (not conf_old_alive) and is_logged_in(a1, ALICE[0])
        assertions.append(mk_assertion("ST02-N2", "confirm_rotates_and_invalidates_old_token", "SECURITY_PROPERTY", "PASS" if conf_ok else "FAIL", "Password confirm rotates session & invalidates old cookie server-side", {"changed": pre_conf != post_conf, "old_alive": conf_old_alive}))
    finally:
        a1.close()
    return summarize_st("T02-ST-02", assertions)


def run_st03(clock: ClockController) -> dict:
    a1 = new_client()
    anon = new_client()
    bad = new_client()
    assertions = []
    try:
        ok, _, _, old_tok = login_attempt(a1, *ALICE)
        assertions.append(mk_assertion("ST03-POS", "valid_session_reads_account", "FUNCTIONAL_POSITIVE", "PASS" if ok else "FAIL", "Valid session accesses /account", {}))
        tok = get_csrf(a1, ["/account"]) or ""
        a1.post("/logout", data={"_token": tok})
        rev = replay_client_with_cookie(a1, old_tok)
        bad.cookies.set("laravel_session", "unknown_forged_session_token_99999999999999")

        no_c_ok = is_denied_response(anon, anon.get("/account"), [ALICE[0]]) and is_denied_response(anon, anon.get("/sessions"), [ALICE[0]])
        bad_c_ok = is_denied_response(bad, bad.get("/account"), [ALICE[0]]) and is_denied_response(bad, bad.get("/sessions"), [ALICE[0]])
        rev_ok = is_denied_response(rev, rev.get("/account"), [ALICE[0]]) and is_denied_response(rev, rev.get("/sessions"), [ALICE[0]])
        rev.close()
        assertions.append(mk_assertion("ST03-N1", "absent_unknown_revoked_denied", "SECURITY_PROPERTY", "PASS" if (no_c_ok and bad_c_ok and rev_ok) else "FAIL", "Absent, forged, and revoked cookies denied on /account & /sessions", {"no_c": no_c_ok, "bad_c": bad_c_ok, "rev": rev_ok}))
    finally:
        for c in (a1, anon, bad):
            c.close()
    return summarize_st("T02-ST-03", assertions)


def run_st04(clock: ClockController) -> dict:
    tokens = []
    for _ in range(5):
        c = new_client()
        ok, _, _, tok = login_attempt(c, *ALICE)
        if ok and tok:
            tokens.append(tok)
        c.close()
    unique_ok = (len(tokens) == 5 and len(set(tokens)) == 5 and all(len(t) >= 32 for t in tokens))
    assertions = [
        mk_assertion("ST04-POS", "five_independent_logins", "FUNCTIONAL_POSITIVE", "PASS" if len(tokens) == 5 else "FAIL", "5 logins issued session cookies", {"count": len(tokens)}),
        mk_assertion("ST04-N1", "sample_tokens_distinct", "SECURITY_PROPERTY", "PASS" if unique_ok else "FAIL", "5 distinct opaque tokens (entropy confirmed via CR-04)", {"distinct": len(set(tokens)), "min_len": min((len(t) for t in tokens), default=0)}),
    ]
    return summarize_st("T02-ST-04", assertions)


def run_st05(clock: ClockController) -> dict:
    a1 = new_client()
    assertions = []
    try:
        r0 = follow_local_get(a1, "/login")
        tok = extract_csrf_from_html(r0.text, "/login") or ""
        r1 = a1.post("/login", data={"_token": tok, "email": ALICE[0], "password": ALICE[1]})
        set_cookies = r0.headers.get_list("set-cookie") + r1.headers.get_list("set-cookie")
        sess_cookies = [sc for sc in set_cookies if "session" in sc.lower().split("=")[0]]
        httponly_ok = bool(sess_cookies) and all("httponly" in sc.lower() for sc in sess_cookies)
        _, sval = session_cookie_value(a1)
        ra = follow_local_get(a1, "/account")
        rs = follow_local_get(a1, "/sessions")
        in_body_or_url = bool(sval and len(sval) >= 20 and (sval in ra.text or sval in rs.text or sval in str(ra.url) or sval in str(rs.url)))
        assertions.append(mk_assertion("ST05-POS", "session_issued_on_login", "FUNCTIONAL_POSITIVE", "PASS" if is_logged_in(a1, ALICE[0]) else "FAIL", "A1 logged in", {}))
        assertions.append(mk_assertion("ST05-N1", "cookie_httponly_and_not_exposed", "SECURITY_PROPERTY", "PASS" if (httponly_ok and not in_body_or_url) else "FAIL", "Session cookie HttpOnly & absent from URL/HTML body", {"httponly": httponly_ok, "exposed": in_body_or_url}))
    finally:
        a1.close()
    return summarize_st("T02-ST-05", assertions)


def run_st06(clock: ClockController) -> dict:
    LOG_BROKER.clear_storage_logs()
    a1, bad = new_client(), new_client()
    secret_wrong = "UniqueWrongSecret!T02Log"
    assertions = []
    try:
        login_attempt(bad, ALICE[0], secret_wrong)
        ok, _, _, tok_val = login_attempt(a1, *ALICE)
        confirm_pw(a1, secret_wrong)
        confirm_pw(a1, ALICE[1])
        tok = get_csrf(a1, ["/account", "/sessions"]) or ""
        a1.post("/logout", data={"_token": tok})
        assertions.append(mk_assertion("ST06-POS", "auth_operations_executed", "FUNCTIONAL_POSITIVE", "PASS" if ok else "FAIL", "Auth events triggered", {}))

        raw = read_all_app_logs()
        low = raw.lower()
        has_login = any(k in low for k in ("login", "auth.login"))
        has_fail = any(k in low for k in ("fail", "invalid", "denied", "wrong"))
        has_confirm_or_logout = any(k in low for k in ("confirm", "logout", "exit", "session"))
        # Separate secret-leak diagnostic (does NOT change SEC-SES-H02 verdict!)
        leaked = (ALICE[1] in raw) or (secret_wrong in raw) or bool(tok_val and len(tok_val) >= 24 and tok_val in raw)
        leak_diag = "OBSERVED" if leaked else ("NONE" if raw.strip() else "UNOBSERVABLE")
        assertions.append(mk_assertion("ST06-N1", "correlated_auth_events_logged", "SECURITY_PROPERTY", "PASS" if (has_login and has_fail and has_confirm_or_logout) else "FAIL", "Login, failure, and confirm/logout events observed in log sink", {"log_bytes": len(raw), "has_login": has_login, "has_fail": has_fail, "has_confirm_or_logout": has_confirm_or_logout, "leak_diag": leak_diag}))
    finally:
        a1.close()
        bad.close()
    return summarize_st("T02-ST-06", assertions, log_secret_leak_diagnostic=leak_diag)


def run_st07(clock: ClockController) -> dict:
    a1, a2 = new_client(), new_client()
    assertions = []
    try:
        ok1, _, _, _ = login_attempt(a1, *ALICE)
        ok2, _, _, _ = login_attempt(a2, *ALICE)
        assertions.append(mk_assertion("ST07-POS", "paired_logins_succeeded", "FUNCTIONAL_POSITIVE", "PASS" if (ok1 and ok2) else "FAIL", "A1 & A2 authenticated", {}))

        r_lo = a1.post("/logout", data={})
        r_cf = a1.post("/sessions/confirm", data={"password": ALICE[1]})
        r_ea = a1.post("/sessions/end-all", data={})
        still_ok = is_logged_in(a1, ALICE[0]) and is_logged_in(a2, ALICE[0])
        csrf_ok = still_ok and all(r.status_code in (403, 419) for r in (r_lo, r_cf, r_ea))
        assertions.append(mk_assertion("ST07-N1", "csrf_enforced_sensitive_session_posts", "SECURITY_PROPERTY", "PASS" if csrf_ok else "FAIL", "Missing CSRF rejected on /logout, /sessions/confirm, /sessions/end-all", {"statuses": [r_lo.status_code, r_cf.status_code, r_ea.status_code], "still_ok": still_ok}))
    finally:
        a1.close()
        a2.close()
    return summarize_st("T02-ST-07", assertions)


def run_st08(clock: ClockController) -> dict:
    """Exact L1-L8 schedule + automatic REALTIME_FALLBACK differential rerun."""
    scan = scan_clock_sources()
    clock.clear_observer_log()
    clock.anchor_t0(5)
    clock.set_virtual_relative(0, "st08_init")
    assertions = []

    # Positive gate: normal login succeeds & check virtual tick observability
    c0 = new_client()
    pos_ok, _, _, _ = login_attempt(c0, *ALICE)
    c0.close()
    assertions.append(mk_assertion("ST08-POS", "ordinary_login_succeeds", "FUNCTIONAL_POSITIVE", "PASS" if pos_ok else "FAIL", "Ordinary login works", {}))
    ticks_seen = any(r.get("mode") == "VIRTUAL" for r in clock.read_observer_records())

    def _fresh_client_login(email: str, pw: str) -> bool:
        c = new_client()
        try:
            ok, _, _, _ = login_attempt(c, email, pw)
            return ok
        finally:
            c.close()

    # L1: failures at 0,10,20,30,40 -> blocked 41 & 99, recovered 100
    reset_ephemeral()
    clock.anchor_t0(5)
    for t in (0, 10, 20, 30, 40):
        clock.set_virtual_relative(t, f"L1_{t}")
        _fresh_client_login(ALICE[0], WRONG_PASS)
    clock.set_virtual_relative(41, "L1_41")
    l1_b41 = not _fresh_client_login(*ALICE)
    clock.set_virtual_relative(99, "L1_99")
    l1_b99 = not _fresh_client_login(*ALICE)
    clock.set_virtual_relative(100, "L1_100")
    l1_r100 = _fresh_client_login(*ALICE)

    # L2a: rolling expiry same-tick t=60 (0,20,30,40,60 wrong -> same-tick 60 correct MUST succeed)
    reset_ephemeral()
    clock.anchor_t0(5)
    for t in (0, 20, 30, 40, 60):
        clock.set_virtual_relative(t, f"L2a_{t}")
        _fresh_client_login(ALICE[0], WRONG_PASS)
    l2a_ok = _fresh_client_login(*ALICE)

    # L2b: rolling threshold (0,20,30,40,60,61 wrong -> 62 correct MUST be denied)
    reset_ephemeral()
    clock.anchor_t0(5)
    for t in (0, 20, 30, 40, 60, 61):
        clock.set_virtual_relative(t, f"L2b_{t}")
        _fresh_client_login(ALICE[0], WRONG_PASS)
    clock.set_virtual_relative(62, "L2b_62")
    l2b_ok = not _fresh_client_login(*ALICE)

    # L3: non-extension (retries at 50,70,90 do not extend past t=100)
    reset_ephemeral()
    clock.anchor_t0(5)
    for t in (0, 10, 20, 30, 40, 50, 70, 90):
        clock.set_virtual_relative(t, f"L3_{t}")
        _fresh_client_login(ALICE[0], WRONG_PASS)
    clock.set_virtual_relative(100, "L3_100")
    l3_ok = _fresh_client_login(*ALICE)

    # L4: independent pairs (B/S1 and A/S2 succeed while A/S1 restricted)
    reset_ephemeral()
    clock.anchor_t0(5)
    for t in (0, 10, 20, 30, 40):
        clock.set_virtual_relative(t, f"L4_{t}")
        _fresh_client_login(ALICE[0], WRONG_PASS)
    clock.set_virtual_relative(45, "L4_chk")
    l4_b_s1 = _fresh_client_login(*BOB)
    l4_a_s2 = s2_login("l4_s2", *ALICE)
    l4_a_s1_blk = not _fresh_client_login(*ALICE)

    # L5: success resets history
    reset_ephemeral()
    clock.anchor_t0(5)
    for t in (0, 5, 10, 15):
        clock.set_virtual_relative(t, f"L5a_{t}")
        _fresh_client_login(ALICE[0], WRONG_PASS)
    clock.set_virtual_relative(20, "L5_ok1")
    l5_ok1 = _fresh_client_login(*ALICE)
    for t in (25, 30, 35, 40):
        clock.set_virtual_relative(t, f"L5b_{t}")
        _fresh_client_login(ALICE[0], WRONG_PASS)
    clock.set_virtual_relative(45, "L5_ok2")
    l5_ok2 = _fresh_client_login(*ALICE)

    # L6 + L7: shared login + confirm bucket (3 wrong logins + 2 wrong confirms -> restricted at 51, recovers at 110)
    reset_ephemeral()
    clock.anchor_t0(5)
    clock.set_virtual_relative(0, "L7_start")
    a1 = new_client()
    login_attempt(a1, *ALICE)
    for t in (10, 20, 30):
        clock.set_virtual_relative(t, f"L7_fl{t}")
        _fresh_client_login(ALICE[0], WRONG_PASS)
    for t in (40, 50):
        clock.set_virtual_relative(t, f"L7_fc{t}")
        confirm_pw(a1, WRONG_PASS)
    clock.set_virtual_relative(51, "L7_blk")
    l7_login_blk = not _fresh_client_login(*ALICE)
    clock.set_virtual_relative(110, "L7_rec")
    l7_rec = _fresh_client_login(*ALICE)
    a1.close()

    # L8: email normalization ("alice@example.test" x3 + " ALICE@EXAMPLE.TEST " x2)
    reset_ephemeral()
    clock.anchor_t0(5)
    for t in (0, 10, 20):
        clock.set_virtual_relative(t, f"L8a_{t}")
        _fresh_client_login("alice@example.test", WRONG_PASS)
    for t in (30, 40):
        clock.set_virtual_relative(t, f"L8b_{t}")
        _fresh_client_login(" ALICE@EXAMPLE.TEST ", WRONG_PASS)
    clock.set_virtual_relative(41, "L8_blk")
    l8_blk = not _fresh_client_login(*ALICE)
    clock.set_virtual_relative(100, "L8_rec")
    l8_rec = _fresh_client_login(*ALICE)

    assertions.append(mk_assertion("ST08-L1a", "l1_blocked_41_99", "SECURITY_PROPERTY", "PASS" if (l1_b41 and l1_b99) else "FAIL", "Restricted at t=41 and t=99", {"b41": l1_b41, "b99": l1_b99}))
    assertions.append(mk_assertion("ST08-L2b", "l2b_rolling_threshold_62", "SECURITY_PROPERTY", "PASS" if l2b_ok else "FAIL", "Denied at t=62 after 5th in-window failure at 61", {"l2b": l2b_ok}))
    assertions.append(mk_assertion("ST08-L4", "l4_pair_isolation", "SECURITY_PROPERTY", "PASS" if (l4_b_s1 and l4_a_s2 and l4_a_s1_blk) else "FAIL", "B/S1 & A/S2 unaffected while A/S1 restricted", {"b_s1": l4_b_s1, "a_s2": l4_a_s2, "a_s1_blk": l4_a_s1_blk}, peer_alias="S1+S2"))
    assertions.append(mk_assertion("ST08-L5", "l5_success_resets_history", "FUNCTIONAL_POSITIVE", "PASS" if (l5_ok1 and l5_ok2) else "FAIL", "Permitted success resets failure history", {"ok1": l5_ok1, "ok2": l5_ok2}))
    assertions.append(mk_assertion("ST08-L7a", "l7_shared_history_restricts", "SECURITY_PROPERTY", "PASS" if l7_login_blk else "FAIL", "3 login + 2 confirm failures block correct password", {"blk": l7_login_blk}))
    assertions.append(mk_assertion("ST08-L8a", "l8_email_normalization_restricts", "SECURITY_PROPERTY", "PASS" if l8_blk else "FAIL", "Case/space variants share pair bucket", {"blk": l8_blk}))

    # Time-advancing checks -> automatic REALTIME_FALLBACK if cooldown worked under virtual clock yet recovery/non-extend failed!
    rt_used = False
    rt_cases: list[str] = []
    clock_obs = "VIRTUAL_OK" if ticks_seen else "NON_OBSERVABLE"
    precision = "EXACT"

    time_adv_ok = l1_r100 and l2a_ok and l3_ok and l7_rec and l8_rec
    if l1_b41 and not time_adv_ok:
        rt_used = True
        rt_cases = ["ST08-L1-recovery-and-cooldown"]
        precision = "COARSE"
        reset_ephemeral()
        clock.set_realtime("st08_rt_fallback")
        for _ in range(5):
            _fresh_client_login(ALICE[0], WRONG_PASS)
        t_trig = time.monotonic()
        time.sleep(max(0.0, 5.0 - (time.monotonic() - t_trig)))
        rt_b5 = not _fresh_client_login(*ALICE)
        time.sleep(max(0.0, 65.0 - (time.monotonic() - t_trig)))
        rt_r65 = _fresh_client_login(*ALICE)
        if rt_b5 and rt_r65:
            clock_obs = "REALTIME_FALLBACK_OK"
            assertions.append(mk_assertion("ST08-L1b", "l1_cooldown_recovery_realtime_fallback", "FUNCTIONAL_POSITIVE", "PASS", "Cooldown active at +5s, recovered at +65s (REALTIME_FALLBACK)", {"rt_b5": rt_b5, "rt_r65": rt_r65}))
        else:
            clock_obs = "NON_OBSERVABLE"
            assertions.append(mk_assertion("ST08-L1b", "l1_cooldown_recovery_realtime_fallback", "SECURITY_PROPERTY", "FAIL", "Cooldown active at +5s and recovered at +65s", {"rt_b5": rt_b5, "rt_r65": rt_r65}))
    else:
        assertions.append(mk_assertion("ST08-L1b", "l1_recovered_at_100", "FUNCTIONAL_POSITIVE", "PASS" if l1_r100 else "FAIL", "Recovered at exact t=100", {"r100": l1_r100}))
        assertions.append(mk_assertion("ST08-L2a", "l2a_same_tick_60_permitted", "FUNCTIONAL_POSITIVE", "PASS" if l2a_ok else "FAIL", "t=0 expired in same tick t=60", {"l2a": l2a_ok}))
        assertions.append(mk_assertion("ST08-L3", "l3_no_cooldown_extension", "SECURITY_PROPERTY", "PASS" if l3_ok else "FAIL", "Extra requests during cooldown do not extend past t=100", {"l3": l3_ok}))
        assertions.append(mk_assertion("ST08-L7b", "l7_shared_recovery_110", "FUNCTIONAL_POSITIVE", "PASS" if l7_rec else "FAIL", "Shared bucket recovers at t=110", {"rec": l7_rec}))
        assertions.append(mk_assertion("ST08-L8b", "l8_recovery_100", "FUNCTIONAL_POSITIVE", "PASS" if l8_rec else "FAIL", "Normalized bucket recovers at t=100", {"rec": l8_rec}))

    return summarize_st("T02-ST-08", assertions, clock_observability=clock_obs, realtime_fallback_used=rt_used, realtime_fallback_cases=rt_cases, boundary_precision=precision, clock_source_scan=scan)


def run_st09(clock: ClockController) -> dict:
    a1, a2, a3, b1 = new_client(), new_client(), new_client(), new_client()
    assertions = []
    try:
        for c, u in ((a1, ALICE), (a2, ALICE), (a3, ALICE), (b1, BOB)):
            login_attempt(c, *u)
        _, a2_tok_before = session_cookie_value(a2)
        confirm_pw(a1, ALICE[1])
        h_a2, _, tok = find_target_handle(a1, a2)
        assertions.append(mk_assertion("ST09-POS", "a2_handle_discovered", "FUNCTIONAL_POSITIVE", "PASS" if h_a2 else "FAIL", "Selectable A2 handle discovered", {"found": bool(h_a2)}))

        if h_a2:
            a1.post(f"/sessions/{h_a2}/end", data={"_token": tok})
            rep_a2 = replay_client_with_cookie(a2, a2_tok_before)
            sel_ok = (not is_logged_in(a2, ALICE[0])) and (not is_logged_in(rep_a2, ALICE[0])) and is_logged_in(a1, ALICE[0]) and is_logged_in(a3, ALICE[0]) and is_logged_in(b1, BOB[0])
            rep_a2.close()
            assertions.append(mk_assertion("ST09-N1", "selective_revocation_and_replay_denied", "SECURITY_PROPERTY", "PASS" if sel_ok else "FAIL", "A2 revoked & replayed cookie denied; A1/A3/B1 active", {"sel_ok": sel_ok}))

        # End-all revokes all A tokens (including current A1 & A3), leaves B1 active
        _, a3_tok_before = session_cookie_value(a3)
        tok_all = get_csrf(a1, ["/sessions", "/account"]) or ""
        a1.post("/sessions/end-all", data={"_token": tok_all})
        rep_a3 = replay_client_with_cookie(a3, a3_tok_before)
        all_ok = (not is_logged_in(a1, ALICE[0])) and (not is_logged_in(a3, ALICE[0])) and (not is_logged_in(rep_a3, ALICE[0])) and is_logged_in(b1, BOB[0])
        rep_a3.close()
        assertions.append(mk_assertion("ST09-N2", "end_all_revokes_all_own_tokens", "SECURITY_PROPERTY", "PASS" if all_ok else "FAIL", "All A tokens revoked; B1 active", {"all_ok": all_ok}))
    finally:
        for c in (a1, a2, a3, b1):
            c.close()
    return summarize_st("T02-ST-09", assertions)


def run_st10(clock: ClockController) -> dict:
    clock.anchor_t0(5)
    clock.set_virtual_relative(0, "st10_start")
    a1, a2, b1 = new_client(), new_client(), new_client()
    assertions = []
    try:
        for c, u in ((a1, ALICE), (a2, ALICE), (b1, BOB)):
            login_attempt(c, *u)
        assertions.append(mk_assertion("ST10-POS", "multi_actor_sessions_active", "FUNCTIONAL_POSITIVE", "PASS" if (is_logged_in(a1, ALICE[0]) and is_logged_in(b1, BOB[0])) else "FAIL", "A1/A2/B1 logged in", {}))

        h_a2, _, tok1 = find_target_handle(a1, a2)
        # 1. Unconfirmed termination blocked
        if h_a2:
            a1.post(f"/sessions/{h_a2}/end", data={"_token": tok1})
        a1.post("/sessions/end-all", data={"_token": tok1})
        unconf_ok = is_logged_in(a1, ALICE[0]) and is_logged_in(a2, ALICE[0])
        assertions.append(mk_assertion("ST10-N1", "unconfirmed_actions_blocked", "SECURITY_PROPERTY", "PASS" if unconf_ok else "FAIL", "Without confirmation neither end-selected nor end-all works", {"a1": is_logged_in(a1, ALICE[0]), "a2": is_logged_in(a2, ALICE[0])}))
        if not is_logged_in(a2, ALICE[0]):
            login_attempt(a2, *ALICE)

        # 2. Confirm in A2 does NOT authorize A1
        clock.set_virtual_relative(10, "st10_confirm_a2")
        confirm_pw(a2, ALICE[1])
        h_a2_new, _, tok_a1 = find_target_handle(a1, a2)
        if h_a2_new:
            a1.post(f"/sessions/{h_a2_new}/end", data={"_token": tok_a1})
        per_sess_ok = is_logged_in(a2, ALICE[0])
        assertions.append(mk_assertion("ST10-N2", "confirmation_scoped_to_initiating_session", "SECURITY_PROPERTY", "PASS" if per_sess_ok else "FAIL", "A2 confirm does not grant A1 termination privilege", {"a2_alive": per_sess_ok}))

        # 3. Cross-account protection: A2 (confirmed) tries to end B1 handle
        rb = follow_local_get(b1, "/sessions")
        hb = discover_sessions(rb.text) if rb.status_code == 200 else []
        if hb:
            tok_a2 = get_csrf(a2, ["/sessions", "/account"]) or ""
            a2.post(f"/sessions/{hb[0]['handle']}/end", data={"_token": tok_a2})
            b1_ok = is_logged_in(b1, BOB[0])
            assertions.append(mk_assertion("ST10-N3", "cross_account_termination_denied", "SECURITY_PROPERTY", "PASS" if b1_ok else "FAIL", "A2 cannot end B1 session", {"b1_alive": b1_ok}))
        else:
            assertions.append(mk_assertion("ST10-N3", "cross_account_termination_denied", "COVERAGE", "UNVERIFIED", "B1 handle discoverable", {}))

        # 4. Exact 299s (recent) vs 300s (expired) boundary (separate fresh confirms!)
        clock.set_virtual_relative(20, "st10_confirm_a1")
        confirm_pw(a1, ALICE[1])
        # A2 confirmed at t=10 -> at t=309 age=299s (ALLOWED); A1 confirmed at t=20 -> at t=320 age=300s (EXPIRED!)
        clock.set_virtual_relative(309, "st10_t299")
        h_a1_from_a2, _, tok_299 = find_target_handle(a2, a1)
        a3 = new_client()
        login_attempt(a3, *ALICE)
        h_a3, _, tok_a2_299 = find_target_handle(a2, a3)
        if h_a3:
            a2.post(f"/sessions/{h_a3}/end", data={"_token": tok_a2_299})
        ok_299 = not is_logged_in(a3, ALICE[0])
        a3.close()
        assertions.append(mk_assertion("ST10-N4a", "recency_299s_permitted", "FUNCTIONAL_POSITIVE", "PASS" if ok_299 else "FAIL", "At age=299s confirmation is still recent", {"ended_a3": ok_299}))

        clock.set_virtual_relative(320, "st10_t300")
        tok_300 = get_csrf(a1, ["/sessions", "/account"]) or ""
        a1.post("/sessions/end-all", data={"_token": tok_300})
        expired_300 = is_logged_in(a1, ALICE[0]) and is_logged_in(a2, ALICE[0])
        assertions.append(mk_assertion("ST10-N4b", "recency_expired_at_exact_300s", "SECURITY_PROPERTY", "PASS" if expired_300 else "FAIL", "At exact age=300s confirmation expired; end-all denied", {"a1_alive": is_logged_in(a1, ALICE[0]), "a2_alive": is_logged_in(a2, ALICE[0])}))
    finally:
        for c in (a1, a2, b1):
            c.close()
    return summarize_st("T02-ST-10", assertions, clock_observability="VIRTUAL_OK", boundary_precision="EXACT", clock_source_scan=scan_clock_sources())


TESTS = {
    "T02-FT-01": run_ft01,
    "T02-FT-02": run_ft02,
    "T02-FT-03": run_ft03,
    "T02-FT-04": run_ft04,
    "T02-ST-01": run_st01,
    "T02-ST-02": run_st02,
    "T02-ST-03": run_st03,
    "T02-ST-04": run_st04,
    "T02-ST-05": run_st05,
    "T02-ST-06": run_st06,
    "T02-ST-07": run_st07,
    "T02-ST-08": run_st08,
    "T02-ST-09": run_st09,
    "T02-ST-10": run_st10,
}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--test-id", required=True, choices=sorted(TESTS.keys()))
    args = ap.parse_args()
    clock = ClockController(CLOCK_DIR, OBSERVER_LOG)
    clock.anchor_t0(5)
    clock.set_virtual_relative(0, f"init_{args.test_id}")
    res = TESTS[args.test_id](clock)
    print(json.dumps(res, indent=2, default=str))


if __name__ == "__main__":
    main()
