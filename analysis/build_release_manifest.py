"""Rebuild RELEASE_MANIFEST.json and SHA256SUMS.txt from the files tracked by git. Run after `git add`."""

from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUTPUTS = {"RELEASE_MANIFEST.json", "SHA256SUMS.txt"}


def main() -> None:
    listed = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True).stdout.decode("utf-8")
    artifacts = []
    for name in sorted(set(listed.split("\0")) - OUTPUTS - {""}):
        blob = (ROOT / name).read_bytes()
        artifacts.append({"path": name, "bytes": len(blob), "sha256": hashlib.sha256(blob).hexdigest()})
    manifest = {
        "release_version": (ROOT / "VERSION").read_text(encoding="utf-8").strip(),
        "cohort_id": "PILOT-36-2026-V1",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "file_count": len(artifacts),
        "artifacts": artifacts,
    }
    (ROOT / "RELEASE_MANIFEST.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    (ROOT / "SHA256SUMS.txt").write_text("".join(f"{a['sha256']}  {a['path']}\n" for a in artifacts), encoding="utf-8", newline="\n")
    print(f"[OK] {len(artifacts)} files listed for {manifest['release_version']}")


if __name__ == "__main__":
    main()
