"""Controlled UTC virtual clock writer (atomic rename on :ro-to-app dir) + observer verifier."""

from __future__ import annotations

import json
import math
import os
import time
from dataclasses import dataclass
from pathlib import Path


@dataclass
class TickRecord:
    mode: str
    tick_id: str
    epoch_utc: int | None


class ClockController:
    def __init__(self, clock_dir: Path, observer_log: Path) -> None:
        self.clock_dir = Path(clock_dir)
        self.observer_log = Path(observer_log)
        self.clock_dir.mkdir(parents=True, exist_ok=True)
        self.tick_file = self.clock_dir / "tick.json"
        self._seq = 0
        self.t0: int | None = None
        self._last_epoch: int | None = None

    def anchor_t0(self, positive_offset_seconds: int = 5) -> int:
        """Anchor t0 at ceiling of current UTC OS time + small documented positive offset."""
        self.t0 = int(math.ceil(time.time())) + positive_offset_seconds
        self._last_epoch = None
        return self.t0

    def _atomic_write(self, payload: dict) -> None:
        tmp = self.clock_dir / f".tick.{os.getpid()}.{self._seq}.tmp"
        data = (json.dumps(payload, sort_keys=True) + "\n").encode("utf-8")
        with open(tmp, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, self.tick_file)

    def set_virtual_relative(self, offset_seconds: int, label: str = "") -> TickRecord:
        if self.t0 is None:
            self.anchor_t0()
        assert self.t0 is not None
        epoch = self.t0 + int(offset_seconds)
        if self._last_epoch is not None and epoch < self._last_epoch:
            raise ValueError(
                f"Non-monotonic virtual clock transition forbidden within case: {epoch} < {self._last_epoch}"
            )
        self._seq += 1
        tick_id = f"v{self._seq:04d}_t+{offset_seconds}s" + (f"_{label}" if label else "")
        self._atomic_write({"mode": "VIRTUAL", "tick_id": tick_id, "epoch_utc": epoch})
        self._last_epoch = epoch
        return TickRecord(mode="VIRTUAL", tick_id=tick_id, epoch_utc=epoch)

    def set_realtime(self, label: str = "fallback") -> TickRecord:
        self._seq += 1
        tick_id = f"rt{self._seq:04d}_{label}"
        self._atomic_write({"mode": "REALTIME", "tick_id": tick_id, "epoch_utc": None})
        self._last_epoch = None
        return TickRecord(mode="REALTIME", tick_id=tick_id, epoch_utc=None)

    def write_corrupt_tick(self) -> None:
        """For CAL-04 negative instrument calibration: malformed tick MUST fail app boot."""
        self._seq += 1
        tmp = self.clock_dir / f".tick.corrupt.{self._seq}.tmp"
        tmp.write_bytes(b"{not-valid-json")
        os.replace(tmp, self.tick_file)

    def remove_tick(self) -> None:
        """For CAL-04 negative instrument calibration: missing tick MUST fail when TEST_CLOCK_REQUIRED=true."""
        if self.tick_file.exists():
            self.tick_file.unlink()

    def clear_observer_log(self) -> None:
        self.observer_log.parent.mkdir(parents=True, exist_ok=True)
        self.observer_log.write_bytes(b"")
        try:
            os.chmod(self.observer_log, 0o666)
        except OSError:
            pass

    def read_observer_records(self) -> list[dict]:
        if not self.observer_log.exists():
            return []
        out: list[dict] = []
        for line in self.observer_log.read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                continue
        return out
