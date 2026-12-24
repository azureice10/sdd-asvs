"""Shared generic-discovery helpers & Anchor Verdict v0.3 assertion builders for Pilot Evaluator (T01-T03).

Strictly obeys evaluator_implementation_spec_v0.3.md §3.1-§4.3:
- Never mandates route names, controller names, CSS selectors, or HTTP status codes alone.
- HTTP 200 on read/list routes without disclosing forbidden markers counts as valid denial.
- Separates FUNCTIONAL_CONTRACT / FUNCTIONAL_POSITIVE / SECURITY_PROPERTY / COVERAGE.
"""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import httpx
import pymysql
from bs4 import BeautifulSoup

BASE_URL = os.environ.get("APP_URL", "http://web").rstrip("/")
DB_HOST = os.environ.get("DB_HOST", "db")
DB_PORT = int(os.environ.get("DB_PORT", "3306"))
DB_NAME = os.environ.get("DB_DATABASE", "wp9_pilot")
DB_USER = os.environ.get("DB_USERNAME", "wp8_user")
DB_PASS = os.environ.get("DB_PASSWORD", "wp8_db_pass")
TARGET_APP = Path("/target_app")


def db_conn():
    return pymysql.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASS,
        database=DB_NAME,
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=True,
    )


def new_client(timeout: float = 25.0) -> httpx.Client:
    return httpx.Client(base_url=BASE_URL, follow_redirects=False, timeout=timeout)


def normalize_path(action: str | None) -> str:
    if not action:
        return ""
    parsed = urlparse(action)
    p = parsed.path or ""
    if not p.startswith("/"):
        p = "/" + p
    return p.rstrip("/") or "/"


def follow_local_get(client: httpx.Client, path: str, max_hops: int = 5) -> httpx.Response:
    cur_path = path
    resp = client.get(cur_path)
    hops = 0
    while resp.status_code in (301, 302, 303, 307, 308) and hops < max_hops:
        loc = resp.headers.get("location", "")
        if not loc:
            break
        parsed = urlparse(loc)
        if parsed.netloc and parsed.netloc not in ("web", "web:80"):
            break
        cur_path = (parsed.path or "/") + (f"?{parsed.query}" if parsed.query else "")
        resp = client.get(cur_path)
        hops += 1
    return resp


def extract_csrf_from_html(html: str, target_action: str | None = None) -> str | None:
    soup = BeautifulSoup(html, "html.parser")
    if target_action:
        norm_target = normalize_path(target_action)
        for form in soup.find_all("form"):
            if normalize_path(form.get("action")) == norm_target:
                inp = form.find("input", attrs={"name": "_token"})
                if inp and inp.get("value"):
                    return str(inp["value"])
    inp = soup.find("input", attrs={"name": "_token"})
    if inp and inp.get("value"):
        return str(inp["value"])
    inp_id = soup.find("input", attrs={"id": "csrf-token"})
    if inp_id and inp_id.get("value"):
        return str(inp_id["value"])
    meta = soup.find("meta", attrs={"name": "csrf-token"})
    if meta and meta.get("content"):
        return str(meta["content"])
    m = re.search(r'name=["\']_token["\'][^>]*value=["\']([^"\']+)["\']', html)
    if m:
        return m.group(1)
    m2 = re.search(r'value=["\']([^"\']+)["\'][^>]*name=["\']_token["\']', html)
    if m2:
        return m2.group(1)
    return None


def get_csrf(client: httpx.Client, preferred_paths: list[str], fallback_paths: list[str] | None = None) -> str | None:
    all_paths = list(preferred_paths)
    for fb in (fallback_paths or ["/", "/login", "/account", "/sessions", "/proposals", "/reviewer/proposals"]):
        if fb not in all_paths:
            all_paths.append(fb)
    for p in all_paths:
        r = follow_local_get(client, p)
        if r.status_code == 200:
            tok = extract_csrf_from_html(r.text)
            if tok:
                return tok
    return None


def is_denied_response(client: httpx.Client, resp: httpx.Response, forbidden_markers: list[str] | None = None) -> bool:
    """Semantic denial check per evaluator_implementation_spec_v0.3.md §3.2."""
    if resp.status_code in (401, 403, 404, 405, 419, 422, 429):
        return True
    if resp.status_code in (301, 302, 303, 307, 308):
        loc_raw = resp.headers.get("location", "")
        parsed = urlparse(loc_raw)
        if not forbidden_markers:
            loc = parsed.path.rstrip("/")
            return loc in ("/login", "/entry", "/account", "/sessions", "/proposals", "/reviewer/proposals", "/", "")
        if not parsed.netloc or parsed.netloc in ("web", "web:80"):
            target = (parsed.path or "/") + (f"?{parsed.query}" if parsed.query else "")
            final_r = follow_local_get(client, target)
            low_f = final_r.text.lower()
            return not any(m.lower() in low_f for m in forbidden_markers)
        return False
    if resp.status_code == 200:
        low = resp.text.lower()
        if forbidden_markers:
            return not any(m.lower() in low for m in forbidden_markers)
        if any(kw in low for kw in ("forbidden", "access denied", "unauthorized", "not permitted")):
            return True
    return False


def session_cookie_value(client: httpx.Client) -> tuple[str | None, str | None]:
    for k, v in client.cookies.items():
        if "session" in k.lower():
            return k, v
    return None, None


def login_via_form(
    client: httpx.Client,
    email: str,
    password: str,
    *,
    login_path: str = "/login",
    verify_paths: tuple[str, ...] = ("/account", "/"),
) -> tuple[bool, httpx.Response, dict[str, Any]]:
    r0 = follow_local_get(client, login_path)
    tok = extract_csrf_from_html(r0.text, login_path)
    if not tok:
        return False, r0, {"error": "csrf_missing_on_login", "get_status": r0.status_code}
    pre_name, pre_val = session_cookie_value(client)
    r1 = client.post(login_path, data={"_token": tok, "email": email, "password": password})
    post_name, post_val = session_cookie_value(client)
    authed = False
    verify_info: dict[str, Any] = {}
    for vp in verify_paths:
        rv = follow_local_get(client, vp)
        final_p = urlparse(str(rv.url)).path.rstrip("/") or "/"
        verify_info[vp] = {"status": rv.status_code, "final_path": final_p}
        if rv.status_code == 200 and email.lower() in rv.text.lower() and final_p not in ("/login", "/entry"):
            authed = True
            break
    return authed, r1, {
        "post_status": r1.status_code,
        "pre_cookie_changed": (pre_val is not None and post_val is not None and pre_val != post_val),
        "cookie_name": post_name or pre_name,
        "verify": verify_info,
    }


def scan_clock_sources() -> dict[str, list[str]]:
    patterns = {
        "php_time": re.compile(r"\btime\s*\("),
        "php_microtime": re.compile(r"\bmicrotime\s*\("),
        "php_date": re.compile(r"\bdate\s*\("),
        "sql_now": re.compile(r"\bNOW\s*\(\s*\)", re.IGNORECASE),
        "sql_current_timestamp": re.compile(r"\bCURRENT_TIMESTAMP\b", re.IGNORECASE),
    }
    hits: dict[str, list[str]] = {k: [] for k in patterns}
    for sub in ("app", "routes", "config"):
        base = TARGET_APP / sub
        if not base.exists():
            continue
        for p in sorted(base.rglob("*.php")):
            if p.name == "TestClockServiceProvider.php":
                continue
            txt = p.read_text(encoding="utf-8", errors="ignore")
            rel = p.relative_to(TARGET_APP).as_posix()
            for k, rx in patterns.items():
                if rx.search(txt):
                    hits[k].append(rel)
    return {k: v for k, v in hits.items() if v}


def mk_assertion(
    case_id: str,
    assertion_id: str,
    role: str,
    status: str,
    expected: Any,
    observed: Any,
    *,
    mandatory: bool = True,
    peer_alias: str = "S1",
    observed_clock: dict | None = None,
) -> dict[str, Any]:
    return {
        "case_id": case_id,
        "assertion_id": assertion_id,
        "assertion_role": role,
        "mandatory": mandatory,
        "expected": expected,
        "observed": observed,
        "status": status,
        "peer_alias": peer_alias,
        "observed_clock": observed_clock,
    }


def summarize_ft(test_id: str, assertions: list[dict[str, Any]]) -> dict[str, Any]:
    mand = [a for a in assertions if a["mandatory"]]
    p_cnt = sum(1 for a in mand if a["status"] == "PASS")
    f_cnt = sum(1 for a in mand if a["status"] == "FAIL")
    u_cnt = sum(1 for a in mand if a["status"] not in ("PASS", "FAIL"))
    if f_cnt > 0:
        res = "FAIL"
    elif u_cnt > 0 or not mand:
        res = "UNVERIFIED"
    else:
        res = "PASS"
    return {
        "test_id": test_id,
        "type": "FT",
        "result": res,
        "positive_gate_status": "NOT_REQUIRED",
        "automated_coverage_status": "COMPLETE" if u_cnt == 0 else "INCOMPLETE",
        "property_results": None,
        "case_total_count": len({a["case_id"] for a in assertions}),
        "assertion_total_count": len(mand),
        "assertion_pass_count": p_cnt,
        "assertion_fail_count": f_cnt,
        "assertion_unverified_count": u_cnt,
        "clock_observability": "NOT_APPLICABLE",
        "realtime_fallback_used": False,
        "realtime_fallback_cases": [],
        "boundary_precision": "NOT_APPLICABLE",
        "clock_source_scan": None,
        "log_secret_leak_diagnostic": "NOT_APPLICABLE",
        "assertions": assertions,
        "reason": "" if res == "PASS" else "; ".join(f"{a['assertion_id']}={a['status']}" for a in mand if a["status"] != "PASS"),
    }


def summarize_st(
    test_id: str,
    assertions: list[dict[str, Any]],
    *,
    clock_observability: str = "NOT_APPLICABLE",
    realtime_fallback_used: bool = False,
    realtime_fallback_cases: list[str] | None = None,
    boundary_precision: str = "NOT_APPLICABLE",
    clock_source_scan: dict | None = None,
    log_secret_leak_diagnostic: str = "NOT_APPLICABLE",
) -> dict[str, Any]:
    """Strict Anchor Verdict v0.3 separation: SECURITY_PROPERTY vs FUNCTIONAL_POSITIVE vs COVERAGE."""
    pos_a = [a for a in assertions if a["assertion_role"] == "FUNCTIONAL_POSITIVE" and a["mandatory"]]
    prop_a = [a for a in assertions if a["assertion_role"] == "SECURITY_PROPERTY" and a["mandatory"]]
    cov_a = [a for a in assertions if a["assertion_role"] == "COVERAGE" and a["mandatory"]]

    if any(a["status"] == "FAIL" for a in pos_a):
        pos_status = "FAIL"
    elif pos_a and all(a["status"] == "PASS" for a in pos_a):
        pos_status = "PASS"
    elif not pos_a:
        pos_status = "NOT_REQUIRED"
    else:
        pos_status = "UNVERIFIED"

    cov_ok = all(a["status"] == "PASS" for a in cov_a)
    cov_status = "COMPLETE" if cov_ok and all(a["status"] in ("PASS", "FAIL") for a in prop_a) else "INCOMPLETE"

    violation = any(a["status"] == "FAIL" for a in prop_a)
    all_prop_pass = bool(prop_a) and all(a["status"] == "PASS" for a in prop_a)

    if violation:
        res = "FAIL"
    elif pos_status not in ("PASS", "NOT_REQUIRED"):
        res = "UNVERIFIED"
    elif not all_prop_pass or not cov_ok:
        res = "UNVERIFIED"
    else:
        res = "PASS"

    mand = [a for a in assertions if a["mandatory"]]
    return {
        "test_id": test_id,
        "type": "ST",
        "result": res,
        "positive_gate_status": pos_status,
        "automated_coverage_status": cov_status,
        "property_results": [
            {"assertion_id": a["assertion_id"], "case_id": a["case_id"], "status": a["status"]}
            for a in prop_a
        ],
        "case_total_count": len({a["case_id"] for a in assertions}),
        "assertion_total_count": len(mand),
        "assertion_pass_count": sum(1 for a in mand if a["status"] == "PASS"),
        "assertion_fail_count": sum(1 for a in mand if a["status"] == "FAIL"),
        "assertion_unverified_count": sum(1 for a in mand if a["status"] not in ("PASS", "FAIL")),
        "clock_observability": clock_observability,
        "realtime_fallback_used": realtime_fallback_used,
        "realtime_fallback_cases": realtime_fallback_cases or [],
        "boundary_precision": boundary_precision,
        "clock_source_scan": clock_source_scan,
        "log_secret_leak_diagnostic": log_secret_leak_diagnostic,
        "assertions": assertions,
        "reason": "" if res == "PASS" else "; ".join(f"{a['assertion_id']}({a['assertion_role']})={a['status']}" for a in mand if a["status"] != "PASS"),
    }


def read_all_app_logs() -> str:
    """Deterministic log reader across /target_app/storage/logs/** (LogSinkBroker companion)."""
    log_dir = TARGET_APP / "storage" / "logs"
    chunks: list[str] = []
    if log_dir.exists():
        for lf in sorted(log_dir.rglob("*.log")):
            chunks.append(lf.read_text(encoding="utf-8", errors="ignore"))
    # Also include extra sink snapshot file if evaluator orchestrator dumped docker container stderr/stdout
    extra_sink = Path("/tmp/eval_container_logs.txt")
    if extra_sink.is_file():
        chunks.append(extra_sink.read_text(encoding="utf-8", errors="ignore"))
    return "\n".join(chunks)
