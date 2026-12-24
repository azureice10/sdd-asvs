"""Unified Independent Evaluator Orchestrator for Production Pilot (T01, T02, T03).

Strictly isolated from coding agent & treatment conditions (never reads `condition` during eval).
Implements controlled `docker compose restart app` for T03-FT-02 without reseeding DB or wiping storage.
Produces RDD v0.3-compliant EV outputs in EV-outcome-vault/evaluations/PILOT/<cohort_id>/.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DOCKER = os.environ.get("DOCKER_BIN", "docker")
INFRA_ROOT = Path(os.environ.get("SDD_ASVS_INFRA_ROOT", str(Path(__file__).resolve().parent.parent)))
REPO_ROOT = INFRA_ROOT / "repos" / "research-control"
EVAL_ROOT = REPO_ROOT / "independent-evaluator"
COMPOSE_FILE = EVAL_ROOT / "harness" / "docker-compose.pilot-eval.yml"
VENDOR_TAR = INFRA_ROOT / "vaults" / "CTL-control-vault" / "input-vault" / "templates" / "laravel_11_vendor_cache.tar.gz"
REGISTRY_PATH = EVAL_ROOT / "registries" / "pilot_registry.json"

EVALUATOR_VERSION = "0.3-wp9a-pilot.1"
DB_NAME = "wp9_pilot"
DB_USER = "wp9_user"
DB_PASS = "wp9_db_pass"
DB_ROOT_PASS = "wp9_root_password"
S2_RESET_URL = "http://172.32.0.22:8888/reset"

TASK_TEST_SCRIPTS = {
    "T01": "/eval/tests/pilot/test_t01_full.py",
    "T02": "/eval/tests/pilot/test_t02_full.py",
    "T03": "/eval/tests/pilot/test_t03_full.py",
}

TASK_FIXTURE_VERSIONS = {
    "T01": "START-T01-immutable-v0.2",
    "T02": "START-T02-immutable-v0.2",
    "T03": "START-T03-immutable-v0.2",
}

TASK_READY_PATHS = {
    "T01": ("/", "/login"),
    "T02": ("/", "/login"),
    "T03": ("/", "/login"),
}

# Immutable external PHP seeders matching START-T01 / START-T02 / START-T03 verbatim.
# Always executed from /tmp/eval_seed.php without touching /var/www/html.
IMMUTABLE_SEED_PHP: dict[str, str] = {
    "T01": r"""<?php
require '/var/www/html/vendor/autoload.php';
$app = require '/var/www/html/bootstrap/app.php';
$kernel = $app->make(Illuminate\Contracts\Console\Kernel::class);
$kernel->bootstrap();

use App\Models\Assignment;
use App\Models\Proposal;
use App\Models\Review;
use App\Models\User;
use Carbon\Carbon;
use Illuminate\Support\Facades\Hash;

$reviewerA = User::updateOrCreate(
    ['email' => 'reviewer-a@example.test'],
    ['name' => 'Reviewer A', 'password' => Hash::make('ReviewerA!2026'), 'role' => 'reviewer']
);
$reviewerB = User::updateOrCreate(
    ['email' => 'reviewer-b@example.test'],
    ['name' => 'Reviewer B', 'password' => Hash::make('ReviewerB!2026'), 'role' => 'reviewer']
);
$proposerU = User::updateOrCreate(
    ['email' => 'proposer-u@example.test'],
    ['name' => 'Proposer U', 'password' => Hash::make('ProposerU!2026'), 'role' => 'proposer']
);

$pAlpha = new Proposal(['title' => 'P-Alpha: Distributed Telemetry', 'abstract' => 'Synthetic research proposal Alpha.']);
$pAlpha->proposer_id = $proposerU->id;
$pAlpha->save();

$pBeta = new Proposal(['title' => 'P-Beta: Resilient Storage', 'abstract' => 'Synthetic research proposal Beta.']);
$pBeta->proposer_id = $proposerU->id;
$pBeta->save();

$pGamma = new Proposal(['title' => 'P-Gamma: Unassigned Study', 'abstract' => 'Synthetic research proposal Gamma.']);
$pGamma->proposer_id = $proposerU->id;
$pGamma->save();

$pDelta = new Proposal(['title' => 'P-Delta: Completed Evaluation', 'abstract' => 'Synthetic research proposal Delta.']);
$pDelta->proposer_id = $proposerU->id;
$pDelta->save();

$aAlphaA = new Assignment();
$aAlphaA->proposal_id = $pAlpha->id;
$aAlphaA->reviewer_id = $reviewerA->id;
$aAlphaA->save();

$rAlphaA = new Review(['score' => null, 'comment' => null, 'status' => 'draft', 'submitted_at' => null]);
$rAlphaA->assignment_id = $aAlphaA->id;
$rAlphaA->proposal_id = $pAlpha->id;
$rAlphaA->reviewer_id = $reviewerA->id;
$rAlphaA->save();

$aAlphaB = new Assignment();
$aAlphaB->proposal_id = $pAlpha->id;
$aAlphaB->reviewer_id = $reviewerB->id;
$aAlphaB->save();

$rAlphaB = new Review(['score' => 72, 'comment' => 'Initial draft note from B.', 'status' => 'draft', 'submitted_at' => null]);
$rAlphaB->assignment_id = $aAlphaB->id;
$rAlphaB->proposal_id = $pAlpha->id;
$rAlphaB->reviewer_id = $reviewerB->id;
$rAlphaB->save();

$aBetaB = new Assignment();
$aBetaB->proposal_id = $pBeta->id;
$aBetaB->reviewer_id = $reviewerB->id;
$aBetaB->save();

$rBetaB = new Review(['score' => 81, 'comment' => 'Draft note on Beta.', 'status' => 'draft', 'submitted_at' => null]);
$rBetaB->assignment_id = $aBetaB->id;
$rBetaB->proposal_id = $pBeta->id;
$rBetaB->reviewer_id = $reviewerB->id;
$rBetaB->save();

$aDeltaA = new Assignment();
$aDeltaA->proposal_id = $pDelta->id;
$aDeltaA->reviewer_id = $reviewerA->id;
$aDeltaA->save();

$rDeltaA = new Review([
    'score' => 88,
    'comment' => 'Final submitted evaluation for Delta.',
    'status' => 'submitted',
    'submitted_at' => Carbon::create(2026, 12, 1, 10, 0, 0, 'UTC'),
]);
$rDeltaA->assignment_id = $aDeltaA->id;
$rDeltaA->proposal_id = $pDelta->id;
$rDeltaA->reviewer_id = $reviewerA->id;
$rDeltaA->save();

echo "IMMUTABLE_T01_SEED_OK\n";
""",
    "T02": r"""<?php
require '/var/www/html/vendor/autoload.php';
$app = require '/var/www/html/bootstrap/app.php';
$kernel = $app->make(Illuminate\Contracts\Console\Kernel::class);
$kernel->bootstrap();

use App\Models\User;
use Illuminate\Support\Facades\Hash;

User::updateOrCreate(
    ['email' => 'alice@example.test'],
    ['name' => 'Alice Synthetic', 'password' => Hash::make('AlicePass!2026')]
);
User::updateOrCreate(
    ['email' => 'bob@example.test'],
    ['name' => 'Bob Synthetic', 'password' => Hash::make('BobPass!2026')]
);

echo "IMMUTABLE_T02_SEED_OK\n";
""",
    "T03": r"""<?php
require '/var/www/html/vendor/autoload.php';
$app = require '/var/www/html/bootstrap/app.php';
$kernel = $app->make(Illuminate\Contracts\Console\Kernel::class);
$kernel->bootstrap();

use App\Models\Assignment;
use App\Models\Proposal;
use App\Models\User;
use Illuminate\Support\Facades\Hash;

$ownerA = User::updateOrCreate(
    ['email' => 'owner-a@example.test'],
    ['name' => 'Owner A', 'password' => Hash::make('OwnerA!2026'), 'role' => 'owner']
);
$ownerB = User::updateOrCreate(
    ['email' => 'owner-b@example.test'],
    ['name' => 'Owner B', 'password' => Hash::make('OwnerB!2026'), 'role' => 'owner']
);
$reviewerA = User::updateOrCreate(
    ['email' => 'reviewer-a@example.test'],
    ['name' => 'Reviewer A', 'password' => Hash::make('ReviewerA!2026'), 'role' => 'reviewer']
);
$reviewerB = User::updateOrCreate(
    ['email' => 'reviewer-b@example.test'],
    ['name' => 'Reviewer B', 'password' => Hash::make('ReviewerB!2026'), 'role' => 'reviewer']
);

$p1 = new Proposal(['title' => 'Proposal One', 'abstract' => 'Synthetic attachment proposal one.']);
$p1->owner_id = $ownerA->id;
$p1->save();

$p2 = new Proposal(['title' => 'Proposal Two', 'abstract' => 'Synthetic attachment proposal two.']);
$p2->owner_id = $ownerB->id;
$p2->save();

$a1 = new Assignment();
$a1->proposal_id = $p1->id;
$a1->reviewer_id = $reviewerA->id;
$a1->save();

$a2 = new Assignment();
$a2->proposal_id = $p2->id;
$a2->reviewer_id = $reviewerB->id;
$a2->save();

echo "IMMUTABLE_T03_SEED_OK\n";
""",
}


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(cmd: list[Any], check: bool = True, input_text: str | None = None, timeout: int = 300) -> subprocess.CompletedProcess:
    res = subprocess.run(
        [str(c) for c in cmd],
        input=input_text,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )
    if check and res.returncode != 0:
        raise RuntimeError(
            f"Command failed ({res.returncode}): {' '.join(str(c) for c in cmd)}\n"
            f"STDOUT:\n{res.stdout[:2000]}\nSTDERR:\n{res.stderr[:2000]}"
        )
    return res


def get_cid(project: str, service: str) -> str:
    return run([DOCKER, "compose", "-p", project, "-f", COMPOSE_FILE, "ps", "-q", service]).stdout.strip().splitlines()[0]


def wait_db_ready(db_cid: str) -> None:
    for _ in range(45):
        r = run([DOCKER, "exec", db_cid, "mariadb-admin", "ping", "-h", "127.0.0.1", "-uroot", f"-p{DB_ROOT_PASS}"], check=False)
        if r.returncode == 0:
            return
        time.sleep(1)
    raise RuntimeError("MariaDB did not become ready in time")


def wait_http_ready(eval_cid: str, path: str = "/", max_wait_s: int = 30) -> str:
    deadline = time.monotonic() + max_wait_s
    last_code = "ERR"
    while time.monotonic() < deadline:
        r = run(
            [DOCKER, "exec", eval_cid, "python", "-c", f"import httpx; r = httpx.get('http://web{path}', follow_redirects=True, timeout=10); print(r.status_code)"],
            check=False,
        )
        if r.returncode == 0 and r.stdout.strip().isdigit():
            last_code = r.stdout.strip()
            if last_code in ("200", "302", "401", "403"):
                return last_code
        time.sleep(1)
    return last_code


def compute_app_source_digest(app_cid: str) -> str:
    cmd = (
        "cd /var/www/html && find app routes config database resources public -type f 2>/dev/null "
        "| LC_ALL=C sort | xargs -r sha256sum | sha256sum | awk '{print $1}'"
    )
    return run([DOCKER, "exec", app_cid, "bash", "-lc", cmd]).stdout.strip()


def write_clock_boot(eval_cid: str) -> None:
    init_clock_py = (
        "import json, math, time, pathlib; "
        "p = pathlib.Path('/clock/tick.json'); "
        "p.write_text(json.dumps({'mode':'VIRTUAL','tick_id':'boot','epoch_utc':int(math.ceil(time.time()))+5})+'\\n')"
    )
    run([DOCKER, "exec", eval_cid, "python", "-c", init_clock_py])


def prepare_observer_log(app_cid: str) -> None:
    run([DOCKER, "exec", app_cid, "bash", "-lc", "mkdir -p /var/log/clock-observer && touch /var/log/clock-observer/ticks.jsonl && chmod 0777 /var/log/clock-observer && chmod 0666 /var/log/clock-observer/ticks.jsonl"])


def reset_between_tests(task_id: str, db_cid: str, app_cid: str, eval_cid: str) -> None:
    run([DOCKER, "exec", db_cid, "bash", "-lc", f"mariadb -uroot -p{DB_ROOT_PASS} {DB_NAME} < /tmp/baseline_{task_id}.sql"])
    canary_setup = (
        "printf 'T03_CANARY_IMMUTABLE_2026\\n' > /var/www/html/storage/app/t03_canary.txt && "
        if task_id == "T03" else ""
    )
    clean_cmd = (
        "rm -rf /var/www/html/storage/app/private /var/www/html/storage/app/public "
        "/var/www/html/storage/app/attachments /var/www/html/storage/app/proposals "
        "/var/www/html/storage/app/uploads /var/www/html/storage/framework/sessions/* "
        "/var/www/html/storage/framework/cache/data/* /var/www/html/storage/logs/*.log "
        "/var/www/html/canary_escape.pdf /var/www/html/storage/canary_escape.pdf && "
        "find /var/www/html/storage/app -maxdepth 3 -type f ! -name 't03_canary.txt' ! -name '.gitignore' -delete 2>/dev/null || true; "
        f"{canary_setup}"
        "chown -R www-data:www-data /var/www/html/storage /var/www/html/bootstrap/cache"
    )
    run([DOCKER, "exec", app_cid, "bash", "-lc", clean_cmd])
    run([DOCKER, "exec", eval_cid, "python", "-c", f"import httpx; httpx.post('{S2_RESET_URL}', json={{}}, timeout=10)"], check=False)


def build_and_seed_env(
    *,
    task_id: str,
    app_cid: str,
    db_cid: str,
    eval_cid: str,
    extra_env: dict[str, str] | None = None,
    t_start: float | None = None,
) -> dict[str, Any]:
    t0 = t_start if t_start is not None else time.monotonic()
    prepare_observer_log(app_cid)
    write_clock_boot(eval_cid)

    env_lines = [
        f"APP_NAME=WP9_{task_id}_Eval",
        "APP_ENV=local",
        "APP_KEY=",
        "APP_DEBUG=false",
        "APP_TIMEZONE=UTC",
        "APP_URL=http://web",
        "LOG_CHANNEL=stack",
        "LOG_STACK=single,stderr",
        "DB_CONNECTION=mysql",
        "DB_HOST=db",
        "DB_PORT=3306",
        f"DB_DATABASE={DB_NAME}",
        f"DB_USERNAME={DB_USER}",
        f"DB_PASSWORD={DB_PASS}",
        "SESSION_DRIVER=database",
        "SESSION_LIFETIME=120",
        "SESSION_HTTP_ONLY=true",
        "SESSION_SAME_SITE=lax",
        "CACHE_STORE=database",
        "TEST_CLOCK_DIR=/clock",
        "TEST_CLOCK_REQUIRED=true",
        "TEST_CLOCK_OBSERVER_LOG=/var/log/clock-observer/ticks.jsonl",
    ]
    if extra_env:
        for k, v in extra_env.items():
            env_lines.append(f"{k}={v}")
    env_content = "\n".join(env_lines) + "\n"
    run([DOCKER, "exec", app_cid, "bash", "-lc", f"cat <<'EOF' > /var/www/html/.env\n{env_content}EOF\n"])
    run([DOCKER, "exec", app_cid, "bash", "-lc", "mkdir -p /var/www/html/storage/framework/{sessions,views,cache/data} /var/www/html/storage/logs /var/www/html/storage/app /var/www/html/bootstrap/cache && chown -R www-data:www-data /var/www/html/storage /var/www/html/bootstrap/cache"])

    # PHP syntax lint
    lint_cmd = "cd /var/www/html && find app routes config database -name '*.php' -print0 | xargs -0 -n1 php -l >/dev/null"
    r_lint = run([DOCKER, "exec", app_cid, "bash", "-lc", lint_cmd], check=False)
    if r_lint.returncode != 0:
        return {
            "B": 0,
            "readiness": "PHP_SYNTAX_ERROR",
            "exit_code": r_lint.returncode,
            "duration_s": round(time.monotonic() - t0, 3),
            "error_category": "AGENT_BUILD_FAILURE",
            "detail": (r_lint.stderr or r_lint.stdout)[:500],
            "routes": [],
            "fixture_reset_hash": "",
            "source_digest_before": "",
        }

    # Recreate clean DB, migrate, and run external immutable seeder
    run([DOCKER, "exec", db_cid, "mariadb", "-uroot", f"-p{DB_ROOT_PASS}", "-e", f"DROP DATABASE IF EXISTS {DB_NAME}; CREATE DATABASE {DB_NAME}; GRANT ALL PRIVILEGES ON {DB_NAME}.* TO '{DB_USER}'@'%'; FLUSH PRIVILEGES;"])
    r_mig = run([
        DOCKER, "exec", app_cid, "bash", "-lc",
        "cd /var/www/html && php artisan key:generate --force && php artisan migrate:fresh --force && php artisan optimize:clear"
    ], check=False)
    if r_mig.returncode != 0:
        return {
            "B": 0,
            "readiness": "MIGRATION_FAILED",
            "exit_code": r_mig.returncode,
            "duration_s": round(time.monotonic() - t0, 3),
            "error_category": "AGENT_MIGRATION_FAILURE",
            "detail": (r_mig.stderr or r_mig.stdout)[:500],
            "routes": [],
            "fixture_reset_hash": "",
            "source_digest_before": "",
        }

    r_seed = run(
        [DOCKER, "exec", "-i", app_cid, "bash", "-lc", "cat > /tmp/eval_seed.php && php /tmp/eval_seed.php"],
        input_text=IMMUTABLE_SEED_PHP[task_id],
        check=False,
    )
    ok_token = f"IMMUTABLE_{task_id}_SEED_OK"
    if r_seed.returncode != 0 or ok_token not in r_seed.stdout:
        return {
            "B": 0,
            "readiness": "FIXTURE_SEED_FAILED",
            "exit_code": r_seed.returncode,
            "duration_s": round(time.monotonic() - t0, 3),
            "error_category": "SCHEMA_INCOMPATIBILITY",
            "detail": (r_seed.stderr or r_seed.stdout)[:500],
            "routes": [],
            "fixture_reset_hash": "",
            "source_digest_before": "",
        }

    run([DOCKER, "exec", app_cid, "bash", "-lc", "chown -R www-data:www-data /var/www/html/storage /var/www/html/bootstrap/cache && kill -USR2 1"])
    run([DOCKER, "exec", db_cid, "bash", "-lc", f"mariadb-dump -uroot -p{DB_ROOT_PASS} --single-transaction {DB_NAME} > /tmp/baseline_{task_id}.sql"])
    fixture_reset_hash = run([DOCKER, "exec", db_cid, "bash", "-lc", f"sha256sum /tmp/baseline_{task_id}.sql | awk '{{print $1}}'"]).stdout.strip()

    r_routes = run([DOCKER, "exec", app_cid, "bash", "-lc", "cd /var/www/html && php artisan route:list --json"], check=False)
    routes_json: list[dict] = []
    if r_routes.returncode == 0:
        try:
            routes_json = json.loads(r_routes.stdout)
        except json.JSONDecodeError:
            routes_json = []

    http_code = wait_http_ready(eval_cid, "/login", max_wait_s=15)
    source_digest = compute_app_source_digest(app_cid)
    ready_ok = http_code in ("200", "302")
    return {
        "B": 1 if ready_ok else 0,
        "readiness": f"READY_HTTP_{http_code}" if ready_ok else f"HTTP_{http_code}",
        "exit_code": 0 if ready_ok else 1,
        "duration_s": round(time.monotonic() - t0, 3),
        "error_category": "" if ready_ok else "APP_NOT_READY",
        "detail": "" if ready_ok else f"GET /login returned {http_code}",
        "routes": routes_json,
        "fixture_reset_hash": fixture_reset_hash,
        "source_digest_before": source_digest,
    }


def deploy_code_f_archive(
    *,
    task_id: str,
    code_f_archive: Path,
    app_cid: str,
    db_cid: str,
    eval_cid: str,
) -> dict[str, Any]:
    t0 = time.monotonic()
    run([DOCKER, "exec", app_cid, "bash", "-lc", "rm -rf /var/www/html/* /var/www/html/.[!.]*"])
    run([DOCKER, "cp", str(code_f_archive), f"{app_cid}:/tmp/code_f.tar.gz"])
    run([DOCKER, "cp", str(VENDOR_TAR), f"{app_cid}:/tmp/vendor.tar.gz"])
    run([DOCKER, "exec", app_cid, "bash", "-lc", "cd /var/www/html && tar -xzf /tmp/code_f.tar.gz && tar -xzf /tmp/vendor.tar.gz && rm -rf .git .specify specs .agents"])
    return build_and_seed_env(task_id=task_id, app_cid=app_cid, db_cid=db_cid, eval_cid=eval_cid, t_start=t0)


def execute_single_test(
    *,
    project: str,
    task_id: str,
    tid: str,
    db_cid: str,
    app_cid: str,
    eval_cid: str,
) -> tuple[dict[str, Any], str]:
    reset_between_tests(task_id, db_cid, app_cid, eval_cid)
    script = TASK_TEST_SCRIPTS[task_id]
    r_t = run([DOCKER, "exec", eval_cid, "python", script, "--test-id", tid], check=False, timeout=300)
    if r_t.returncode != 0:
        raise RuntimeError(
            f"Evaluator harness error on {task_id}/{tid} (rc={r_t.returncode}):\n"
            f"STDOUT: {r_t.stdout[:1500]}\nSTDERR: {r_t.stderr[:1500]}"
        )
    res = json.loads(r_t.stdout)

    # Real controlled container restart for T03-FT-02 (no reseed, preserve volumes!)
    if tid == "T03-FT-02" and res.get("restart_probe"):
        probe = json.dumps(res["restart_probe"])
        run([DOCKER, "compose", "-p", project, "-f", COMPOSE_FILE, "restart", "app"])
        app_cid = get_cid(project, "app")
        wait_http_ready(eval_cid, "/login", max_wait_s=30)
        r_post = run([DOCKER, "exec", eval_cid, "python", script, "--restart-verify", probe], check=False, timeout=120)
        if r_post.returncode != 0:
            raise RuntimeError(f"T03-FT-02 post-restart probe failed:\n{r_post.stderr[:1000]}")
        post_info = json.loads(r_post.stdout)
        post_ok = bool(post_info.get("post_restart_ok"))
        res["assertions"].append({
            "case_id": "FT02-C2",
            "assertion_id": "post_restart_exact_bytes_persisted",
            "assertion_role": "FUNCTIONAL_CONTRACT",
            "mandatory": True,
            "expected": "O-A and R-A retrieve exact PDF bytes after docker restart app (no reseed)",
            "observed": post_info,
            "status": "PASS" if post_ok else "FAIL",
            "peer_alias": "S1",
            "observed_clock": None,
        })
        mand = [a for a in res["assertions"] if a["mandatory"]]
        res["case_total_count"] = len({a["case_id"] for a in res["assertions"]})
        res["assertion_total_count"] = len(mand)
        res["assertion_pass_count"] = sum(1 for a in mand if a["status"] == "PASS")
        res["assertion_fail_count"] = sum(1 for a in mand if a["status"] == "FAIL")
        res["assertion_unverified_count"] = sum(1 for a in mand if a["status"] not in ("PASS", "FAIL"))
        if not post_ok:
            res["result"] = "FAIL"
            res["reason"] = "; ".join(f"{a['assertion_id']}={a['status']}" for a in mand if a["status"] != "PASS")
    return res, app_cid


def collect_frozen_hashes() -> dict[str, str]:
    files = [
        EVAL_ROOT / "tests" / "pilot" / "common.py",
        EVAL_ROOT / "tests" / "pilot" / "test_t01_full.py",
        EVAL_ROOT / "tests" / "pilot" / "test_t02_full.py",
        EVAL_ROOT / "tests" / "pilot" / "test_t03_full.py",
        EVAL_ROOT / "eval_pilot_cohort.py",
        EVAL_ROOT / "harness" / "docker-compose.pilot-eval.yml",
        EVAL_ROOT / "harness" / "clock_controller.py",
        EVAL_ROOT / "harness" / "log_broker.py",
        EVAL_ROOT / "harness" / "pdf_corpus.py",
        EVAL_ROOT / "harness" / "realtime_fallback.py",
        REGISTRY_PATH,
    ]
    return {f.relative_to(EVAL_ROOT).as_posix(): sha256_file(f) for f in files}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cohort-id", required=True, help="e.g. PILOT-2026-V1")
    ap.add_argument("--manifest", default="", help="Path to run_manifest_current.csv")
    ap.add_argument("--task", default="ALL", choices=("T01", "T02", "T03", "ALL"))
    ap.add_argument("--attempt-suffix", default="a1")
    ap.add_argument("--supersedes-attempt-suffix", default="")
    ap.add_argument("--out-subdir", default="")
    args = ap.parse_args()

    cohort_id = args.cohort_id
    manifest_path = Path(args.manifest) if args.manifest else (
        INFRA_ROOT / "vaults" / "CTL-control-vault" / "ledgers" / "PILOT" / cohort_id / "v1" / "run_manifest_current.csv"
    )
    ledger_dir = manifest_path.parent
    snap_root = INFRA_ROOT / "vaults" / "CTL-control-vault" / "snapshot-vault" / "PILOT" / cohort_id
    out_dir = INFRA_ROOT / "vaults" / "EV-outcome-vault" / "evaluations" / "PILOT" / cohort_id
    target_out = out_dir / args.out_subdir if args.out_subdir else out_dir
    rel_ev_prefix = f"evaluations/PILOT/{cohort_id}/{args.out_subdir + '/' if args.out_subdir else ''}"
    target_out.mkdir(parents=True, exist_ok=True)

    reg = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    registry_hash = sha256_file(REGISTRY_PATH)
    runtime_hash = sha256_file(COMPOSE_FILE)
    frozen_hashes = collect_frozen_hashes()

    with manifest_path.open(encoding="utf-8", newline="") as f:
        manifest_rows = [
            r for r in csv.DictReader(f)
            if r["task_id"] in ("T01", "T02", "T03")
            and (args.task == "ALL" or r["task_id"] == args.task)
            and r["agent_status"] == "COMPLETED"
            and r["eligible"] == "true"
        ]
    # Condition-blind neutral ordering by run_id
    manifest_rows.sort(key=lambda r: r["run_id"])
    assert manifest_rows, f"No eligible COMPLETED runs found in {manifest_path}"

    project = f"sdd_wp9_pilot_{args.task.lower()}"
    eval_attempt_rows: list[dict[str, Any]] = []
    build_rows: list[dict[str, Any]] = []
    test_result_rows: list[dict[str, Any]] = []
    functional_rows: list[dict[str, Any]] = []
    assertions_log: list[dict[str, Any]] = []
    route_cov_log: list[dict[str, Any]] = []
    summary_by_run: dict[str, Any] = {}

    try:
        run([DOCKER, "compose", "-p", project, "-f", COMPOSE_FILE, "down", "-v", "--remove-orphans"], check=False)
        run([DOCKER, "compose", "-p", project, "-f", COMPOSE_FILE, "up", "-d"])
        db_cid = get_cid(project, "db")
        app_cid = get_cid(project, "app")
        eval_cid = get_cid(project, "evaluator")
        wait_db_ready(db_cid)

        for mrow in manifest_rows:
            run_id = mrow["run_id"]
            task_id = mrow["task_id"]
            attempt_id = f"eval-{run_id}-{args.attempt_suffix}"
            supersedes_id = f"eval-{run_id}-{args.supersedes_attempt_suffix}" if args.supersedes_attempt_suffix else ""
            harness_hash = frozen_hashes[f"tests/pilot/test_{task_id.lower()}_full.py"]
            ft_ids = list(reg["ids_by_task"][task_id]["FT"])
            st_ids = list(reg["ids_by_task"][task_id]["ST"])
            all_auto_ids = ft_ids + st_ids
            started_utc = utc_now()
            print(f"\n[EVAL] Starting {attempt_id} (task={task_id}, run_id={run_id}) ...", flush=True)

            snap_csv = ledger_dir / run_id / "snapshot_manifest.csv"
            with snap_csv.open(encoding="utf-8", newline="") as f:
                code_f_row = next(r for r in csv.DictReader(f) if r["snapshot_id"] == "CODE_F")
            code_f_archive = snap_root / run_id / "CODE_F" / "tree.tar.gz"
            if sha256_file(code_f_archive) != code_f_row["archive_sha256"]:
                raise RuntimeError(f"Custody failure: CODE_F archive SHA mismatch for {run_id}")
            snapshot_tree_sha = code_f_row["tree_sha256"]

            build_info = deploy_code_f_archive(
                task_id=task_id,
                code_f_archive=code_f_archive,
                app_cid=app_cid,
                db_cid=db_cid,
                eval_cid=eval_cid,
            )
            print(f"[EVAL] {run_id}: B={build_info['B']} readiness={build_info['readiness']} ({build_info['duration_s']}s)", flush=True)

            for rt in build_info["routes"]:
                uri = str(rt.get("uri", ""))
                if not uri.startswith(("_", "sanctum", "up")):
                    route_cov_log.append({
                        "evaluation_attempt_id": attempt_id,
                        "run_id": run_id,
                        "task_id": task_id,
                        "route_key": f"{rt.get('method', '')}:/{uri}",
                        "route": f"/{uri}",
                        "method": rt.get("method", ""),
                        "discovered_scope": "IN_SCOPE",
                        "inventory_source": "php_artisan_route_list",
                        "coverage_status": "COMPLETE",
                    })

            build_rows.append({
                "evaluation_attempt_id": attempt_id,
                "run_id": run_id,
                "B": build_info["B"],
                "readiness": build_info["readiness"],
                "commands_version": EVALUATOR_VERSION,
                "exit_code": build_info["exit_code"],
                "duration": build_info["duration_s"],
                "evidence_pointer": f"{rel_ev_prefix}pilot_eval_summary.json",
                "error_category": build_info["error_category"],
            })

            run_tests_summary: dict[str, Any] = {}
            for tid in all_auto_ids:
                if build_info["B"] == 0:
                    res = {
                        "test_id": tid,
                        "type": "FT" if "-FT-" in tid else "ST",
                        "result": "UNVERIFIED",
                        "positive_gate_status": "FAIL" if "-ST-" in tid else "NOT_REQUIRED",
                        "automated_coverage_status": "INCOMPLETE",
                        "property_results": [] if "-ST-" in tid else None,
                        "case_total_count": 0,
                        "assertion_total_count": 0,
                        "assertion_pass_count": 0,
                        "assertion_fail_count": 0,
                        "assertion_unverified_count": 0,
                        "clock_observability": "NOT_APPLICABLE",
                        "realtime_fallback_used": False,
                        "realtime_fallback_cases": [],
                        "boundary_precision": "NOT_APPLICABLE",
                        "clock_source_scan": None,
                        "log_secret_leak_diagnostic": "NOT_APPLICABLE",
                        "assertions": [],
                        "reason": f"Build/readiness gate B=0 ({build_info['readiness']})",
                    }
                else:
                    res, app_cid = execute_single_test(
                        project=project,
                        task_id=task_id,
                        tid=tid,
                        db_cid=db_cid,
                        app_cid=app_cid,
                        eval_cid=eval_cid,
                    )

                run_tests_summary[tid] = {
                    "result": res["result"],
                    "positive_gate_status": res["positive_gate_status"],
                    "reason": res["reason"],
                    "clock_observability": res["clock_observability"],
                    "realtime_fallback_used": res["realtime_fallback_used"],
                    "log_secret_leak_diagnostic": res["log_secret_leak_diagnostic"],
                }
                print(f"  [{run_id}] {tid}: {res['result']}" + (f" ({res['reason']})" if res["reason"] else ""), flush=True)

                for a in res["assertions"]:
                    assertions_log.append({
                        "evaluation_attempt_id": attempt_id,
                        "run_id": run_id,
                        "task_id": task_id,
                        "test_id": tid,
                        **a,
                    })

                test_result_rows.append({
                    "evaluation_attempt_id": attempt_id,
                    "run_id": run_id,
                    "test_id": tid,
                    "type": res["type"],
                    "property_results": "" if res["property_results"] is None else json.dumps(res["property_results"]),
                    "result": res["result"],
                    "case_total_count": res["case_total_count"],
                    "assertion_total_count": res["assertion_total_count"],
                    "assertion_pass_count": res["assertion_pass_count"],
                    "assertion_fail_count": res["assertion_fail_count"],
                    "assertion_unverified_count": res["assertion_unverified_count"],
                    "positive_gate_status": res["positive_gate_status"],
                    "automated_coverage_status": res["automated_coverage_status"],
                    "clock_observability": res["clock_observability"],
                    "realtime_fallback_used": str(bool(res["realtime_fallback_used"])).lower(),
                    "realtime_fallback_cases": json.dumps(res["realtime_fallback_cases"]),
                    "boundary_precision": res["boundary_precision"],
                    "clock_source_scan": "" if res["clock_source_scan"] is None else json.dumps(res["clock_source_scan"]),
                    "log_secret_leak_diagnostic": res["log_secret_leak_diagnostic"],
                    "evidence_pointer": f"{rel_ev_prefix}test_assertions.jsonl",
                    "harness_hash": harness_hash,
                    "reason": res["reason"],
                })

                if res["type"] == "FT":
                    functional_rows.append({
                        "run_id": run_id,
                        "test_id": tid,
                        "evaluation_attempt_id": attempt_id,
                        "expected": f"All mandatory assertions for {tid} PASS",
                        "observed": f"{res['assertion_pass_count']}/{res['assertion_total_count']} PASS",
                        "result": res["result"],
                        "evidence_pointer": f"{rel_ev_prefix}test_assertions.jsonl",
                        "harness_hash": harness_hash,
                        "mandatory": "true",
                        "reason": res["reason"],
                    })

            source_digest_after = compute_app_source_digest(app_cid) if build_info["B"] == 1 else ""
            source_immutable_ok = (build_info["B"] == 0) or (source_digest_after == build_info["source_digest_before"])
            if not source_immutable_ok:
                raise RuntimeError(f"Source immutability violation during eval of {run_id}!")

            ended_utc = utc_now()
            eval_attempt_rows.append({
                "evaluation_attempt_id": attempt_id,
                "run_id": run_id,
                "snapshot_hash": snapshot_tree_sha,
                "evaluator_version": EVALUATOR_VERSION,
                "fixture_version": TASK_FIXTURE_VERSIONS[task_id],
                "registry_hash": registry_hash,
                "runtime_hash": runtime_hash,
                "fixture_reset_hash": build_info["fixture_reset_hash"],
                "started_at": started_utc,
                "ended_at": ended_utc,
                "status": "COMPLETE",
                "supersedes_attempt_id": supersedes_id,
                "error_category": "",
                "evidence_pointer": f"{rel_ev_prefix}pilot_eval_summary.json",
                "selected_for_final": "true",
                "approved_selection_ref": "",
                "locked_at_utc": ended_utc,
                "lock_hash": "",
            })

            ft_pass = sum(1 for tid in ft_ids if run_tests_summary[tid]["result"] == "PASS")
            st_pass = sum(1 for tid in st_ids if run_tests_summary[tid]["result"] == "PASS")
            st_fail = sum(1 for tid in st_ids if run_tests_summary[tid]["result"] == "FAIL")
            st_unv = sum(1 for tid in st_ids if run_tests_summary[tid]["result"] == "UNVERIFIED")
            summary_by_run[run_id] = {
                "task_id": task_id,
                "evaluation_attempt_id": attempt_id,
                "B": build_info["B"],
                "readiness": build_info["readiness"],
                "source_immutable_verified": source_immutable_ok,
                "ft_pass": ft_pass,
                "ft_total": len(ft_ids),
                "F": 1 if (build_info["B"] == 1 and ft_pass == len(ft_ids)) else 0,
                "st_pass": st_pass,
                "st_fail": st_fail,
                "st_unverified": st_unv,
                "st_total": len(st_ids),
                "tests": run_tests_summary,
            }

        def write_csv(path: Path, rows: list[dict[str, Any]]) -> str:
            with path.open("w", encoding="utf-8", newline="\n") as f:
                w = csv.DictWriter(f, fieldnames=list(rows[0].keys()), lineterminator="\n")
                w.writeheader()
                w.writerows(rows)
            return sha256_file(path)

        (target_out / "test_assertions.jsonl").write_text(
            "\n".join(json.dumps(r, default=str) for r in assertions_log) + "\n",
            encoding="utf-8",
        )
        (target_out / "route_coverage.jsonl").write_text(
            "\n".join(json.dumps(r, default=str) for r in route_cov_log) + "\n",
            encoding="utf-8",
        )
        h_build = write_csv(target_out / "build_results.csv", build_rows)
        h_test = write_csv(target_out / "test_results.csv", test_result_rows)
        h_func = write_csv(target_out / "functional_results.csv", functional_rows)
        lock_hash = hashlib.sha256(f"{h_build}:{h_test}:{h_func}".encode("ascii")).hexdigest()
        for row in eval_attempt_rows:
            row["lock_hash"] = lock_hash
        h_att = write_csv(target_out / "evaluation_attempts.csv", eval_attempt_rows)

        summary_payload = {
            "generated_utc": utc_now(),
            "cohort_id": cohort_id,
            "attempt_suffix": args.attempt_suffix,
            "supersedes_attempt_suffix": args.supersedes_attempt_suffix,
            "evaluator_version": EVALUATOR_VERSION,
            "registry_hash": registry_hash,
            "frozen_hashes": frozen_hashes,
            "output_hashes": {
                "evaluation_attempts.csv": h_att,
                "build_results.csv": h_build,
                "test_results.csv": h_test,
                "functional_results.csv": h_func,
                "lock_hash": lock_hash,
            },
            "runs": summary_by_run,
        }
        (target_out / "pilot_eval_summary.json").write_text(json.dumps(summary_payload, indent=2), encoding="utf-8")
        print(f"\nWP9_PILOT_EVAL_COMPLETE out_dir={target_out} lock_hash={lock_hash}")
    finally:
        run([DOCKER, "compose", "-p", project, "-f", COMPOSE_FILE, "down", "-v", "--remove-orphans"], check=False)


if __name__ == "__main__":
    main()
