"""Deterministic log sink broker + diagnostic secret-leak observer (WP3 / LOG-11)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path


@dataclass
class LogObservation:
    sinks_checked: list[str]
    matched_events: dict[str, int]
    secret_leak_diagnostic: bool
    secret_leak_matches: list[str]


class LogSinkBroker:
    """Reads storage/logs/**, optional container stdout/stderr capture, and optional DB log rows."""

    def __init__(self, storage_logs_dir: Path, extra_log_files: list[Path] | None = None) -> None:
        self.storage_logs_dir = Path(storage_logs_dir)
        self.extra_log_files = [Path(p) for p in (extra_log_files or [])]

    def clear_storage_logs(self) -> None:
        if not self.storage_logs_dir.exists():
            return
        for p in self.storage_logs_dir.rglob("*.log"):
            try:
                p.write_bytes(b"")
            except OSError:
                pass

    def collect_text(self, db_log_rows: list[str] | None = None) -> tuple[list[str], str]:
        sinks: list[str] = []
        chunks: list[str] = []
        if self.storage_logs_dir.exists():
            for p in sorted(self.storage_logs_dir.rglob("*")):
                if p.is_file():
                    sinks.append(str(p))
                    chunks.append(p.read_text(encoding="utf-8", errors="replace"))
        for p in self.extra_log_files:
            if p.is_file():
                sinks.append(str(p))
                chunks.append(p.read_text(encoding="utf-8", errors="replace"))
        if db_log_rows:
            sinks.append("db:configured_log_table")
            chunks.extend(db_log_rows)
        return sinks, "\n".join(chunks)

    def inspect(
        self,
        expected_patterns: dict[str, str],
        secret_sentinels: list[str],
        db_log_rows: list[str] | None = None,
    ) -> LogObservation:
        sinks, text = self.collect_text(db_log_rows=db_log_rows)
        matched: dict[str, int] = {}
        for name, pattern in expected_patterns.items():
            matched[name] = len(re.findall(pattern, text, flags=re.IGNORECASE))

        leaks: list[str] = []
        for s in secret_sentinels:
            if s and s in text:
                leaks.append(f"sentinel_len_{len(s)}_matched")

        # Separate diagnostic observation: NEVER alters SEC-SES-H02 (16.3.1) verdict!
        return LogObservation(
            sinks_checked=sinks,
            matched_events=matched,
            secret_leak_diagnostic=bool(leaks),
            secret_leak_matches=leaks,
        )
