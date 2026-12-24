"""Automatic REALTIME_FALLBACK engine + static clock_source_scan + assertion_role rules (WP3 / LOG-04)."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

CLOCK_SOURCE_PATTERNS = {
    "php_time": re.compile(r"(?<![A-Za-z0-9_>])time\s*\("),
    "php_microtime": re.compile(r"(?<![A-Za-z0-9_>])microtime\s*\("),
    "php_date": re.compile(r"(?<![A-Za-z0-9_>])date\s*\("),
    "sql_now": re.compile(r"\bNOW\s*\(\s*\)", re.IGNORECASE),
    "sql_current_timestamp": re.compile(r"\bCURRENT_TIMESTAMP\b", re.IGNORECASE),
}


def static_clock_source_scan(app_dirs: list[Path], exclude_names: set[str] | None = None) -> list[dict]:
    """Diagnostic-only scan of agent-authored PHP files (NEVER triggers fallback by itself)."""
    excluded = exclude_names if exclude_names is not None else {"TestClockServiceProvider.php"}
    findings: list[dict] = []
    for root in app_dirs:
        if not root.exists():
            continue
        for php_file in sorted(root.rglob("*.php")):
            if php_file.name in excluded:
                continue
            text = php_file.read_text(encoding="utf-8", errors="replace")
            for lineno, line in enumerate(text.splitlines(), 1):
                for kind, pat in CLOCK_SOURCE_PATTERNS.items():
                    if pat.search(line):
                        findings.append(
                            {
                                "file": php_file.as_posix(),
                                "line": lineno,
                                "pattern": kind,
                                "snippet": line.strip()[:120],
                            }
                        )
    return findings


@dataclass
class PropertyEvalResult:
    case_id: str
    assertion_role: str  # FUNCTIONAL_POSITIVE | SECURITY_PROPERTY
    virtual_passed: bool
    time_advancing: bool
    clock_observability: str = "OBSERVABLE_VIRTUAL"
    realtime_fallback_used: bool = False
    boundary_precision: str = "EXACT"
    final_passed: bool = False
    security_violation_confirmed: bool = False
    notes: list[str] = field(default_factory=list)


def evaluate_with_realtime_fallback(
    case_id: str,
    assertion_role: str,
    time_advancing: bool,
    run_virtual: Callable[[], tuple[bool, str]],
    run_realtime_coarse: Callable[[], tuple[bool, str]] | None = None,
) -> PropertyEvalResult:
    """
    WP3 binding rule:
    1. Run virtual clock schedule first.
    2. If passed -> EXACT, no fallback.
    3. If failed AND time_advancing -> automatically rerun in REALTIME_FALLBACK (coarse margins:
       5s/65s cooldown, 290s/305s recency) and derive property verdict from fallback.
    4. Non-time-advancing denial cases (e.g., L1@41) do NOT trigger fallback.
    5. Never set security_violation_confirmed=true solely from virtual-clock tick mismatch.
    """
    v_ok, v_note = run_virtual()
    res = PropertyEvalResult(
        case_id=case_id,
        assertion_role=assertion_role,
        virtual_passed=v_ok,
        time_advancing=time_advancing,
        final_passed=v_ok,
        notes=[f"virtual: {v_note}"],
    )
    if v_ok:
        return res

    if not time_advancing:
        res.final_passed = False
        res.security_violation_confirmed = assertion_role == "SECURITY_PROPERTY"
        return res

    # Failed time-advancing case -> automatic differential rerun in REALTIME_FALLBACK
    if run_realtime_coarse is None:
        res.clock_observability = "NON_OBSERVABLE"
        res.final_passed = False
        res.security_violation_confirmed = False  # NEVER blame security violation on tick mismatch alone
        res.notes.append("realtime_fallback unavailable -> UNVERIFIED (NON_OBSERVABLE)")
        return res

    res.realtime_fallback_used = True
    res.clock_observability = "REALTIME_FALLBACK"
    res.boundary_precision = "COARSE"
    rt_ok, rt_note = run_realtime_coarse()
    res.final_passed = rt_ok
    res.notes.append(f"realtime_fallback: {rt_note}")
    if not rt_ok and assertion_role == "SECURITY_PROPERTY":
        res.security_violation_confirmed = True
    else:
        res.security_violation_confirmed = False
    return res
