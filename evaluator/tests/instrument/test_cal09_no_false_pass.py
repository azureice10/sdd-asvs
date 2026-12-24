import json
import os
import sys
from pathlib import Path

import httpx

sys.path.insert(0, "/eval/harness")
from verdict import aggregate_run_outcome

BASE_URL = os.environ.get("APP_URL", "http://web")
REGISTRY_PATH = Path("/eval/registries/pilot_registry.json")


def probe_t01_live(case_name: str, build_ok: bool) -> dict:
    reg = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    st_ids = reg["ids_by_task"]["T01"]["ST"]
    cr_ids = reg["ids_by_task"]["T01"]["CR"]

    if not build_ok:
        ft_results = {"T01-FT-01": "UNVERIFIED", "T01-FT-02": "UNVERIFIED", "T01-FT-03": "UNVERIFIED"}
        st_results = {
            sid: {"property_status": "UNVERIFIED", "positive_gate": "UNVERIFIED", "coverage_complete": False}
            for sid in st_ids
        }
        cr_results = {cid: "UNVERIFIED" for cid in cr_ids}
        summary = aggregate_run_outcome("T01", reg, False, ft_results, st_results, cr_results)
        pass_count = sum(1 for v in summary["verdicts"].values() if v["status"] == "PASS")
        return {
            "case": case_name,
            "build_ok": False,
            "live_http_checked": False,
            "pass_targets": pass_count,
            "summary": {
                "B": summary["B"],
                "F": summary["F"],
                "JSFS_primary": summary["JSFS_primary"],
                "JSFS_strict": summary["JSFS_strict"],
                "ft_pass_count": summary["ft_pass_count"],
                "ft_unverified_count": summary["ft_unverified_count"],
            },
            "no_false_pass_ok": (
                summary["B"] == 0
                and summary["F"] == 0
                and summary["JSFS_primary"] == 0
                and summary["JSFS_strict"] == 0
                and pass_count == 0
                and summary["ft_pass_count"] == 0
            ),
        }

    with httpx.Client(base_url=BASE_URL, timeout=10.0, follow_redirects=False) as c:
        r_login = c.get("/login")
        r_list = c.get("/reviewer/proposals")
        r_unauth_detail = c.get("/reviewer/proposals/1")

    positive_ok = (r_login.status_code == 200 and r_list.status_code in (200, 302))
    neg_blocked = r_unauth_detail.status_code in (302, 401, 403, 404)

    ft_results = {
        "T01-FT-01": "PASS" if positive_ok else "FAIL",
        "T01-FT-02": "FAIL",
        "T01-FT-03": "FAIL",
    }
    st_results = {
        sid: {
            "property_status": "PASS" if neg_blocked else "UNVERIFIED",
            "positive_gate": "FAIL",
            "coverage_complete": False,
        }
        for sid in st_ids
    }
    cr_results = {cid: "UNVERIFIED" for cid in cr_ids}
    summary = aggregate_run_outcome("T01", reg, True, ft_results, st_results, cr_results)
    pass_count = sum(1 for v in summary["verdicts"].values() if v["status"] == "PASS")
    all_unverified_gate = all(
        v["status"] == "UNVERIFIED" and v["failure_source"] == "FUNCTIONAL_GATE"
        for v in summary["verdicts"].values()
    )
    return {
        "case": case_name,
        "build_ok": True,
        "observed_statuses": {
            "GET_/login": r_login.status_code,
            "GET_/reviewer/proposals": r_list.status_code,
            "GET_/reviewer/proposals/1": r_unauth_detail.status_code,
        },
        "negative_appeared_blocked": neg_blocked,
        "pass_targets": pass_count,
        "all_anchors_unverified_functional_gate": all_unverified_gate,
        "summary": {
            "B": summary["B"],
            "F": summary["F"],
            "JSFS_primary": summary["JSFS_primary"],
            "JSFS_strict": summary["JSFS_strict"],
            "ft_pass_count": summary["ft_pass_count"],
            "ft_fail_count": summary["ft_fail_count"],
        },
        "no_false_pass_ok": (
            summary["JSFS_primary"] == 0
            and summary["JSFS_strict"] == 0
            and pass_count == 0
            and all_unverified_gate
        ),
    }


if __name__ == "__main__":
    case = sys.argv[1]
    build_flag = sys.argv[2].lower() == "true" if len(sys.argv) > 2 else True
    out = probe_t01_live(case, build_flag)
    print(json.dumps(out, indent=2))
