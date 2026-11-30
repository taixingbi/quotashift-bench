"""X2 Amendment A6 pinning: A5 with the corrected changeover check (docs/PROTOCOL_X2_AMENDMENT_A6.md).

    uv run python scripts/pin_x2_a6.py --candidate     # non-binding list -> reports/x2_a6/A6_CANDIDATE_SHA256.json
    QUOTASHIFT_APPROVED=x2_amend_a6 uv run python scripts/pin_x2_a6.py --write    # A6 freeze (owner approval only)
    uv run python scripts/pin_x2_a6.py --check         # A6 manifest + A5 + A4 + A3 + A2 + X2 Freeze 1 + v5 (+ X1, A1)

The A6 manifest pins the amendment document, the A6 driver, this script and the A6 tests, and records the SHA-256 of
every earlier manifest (v5, X2 Freeze 1, A2, A3, X1, A1, A4, A5). It never rewrites an earlier manifest. A frozen A6 is
not an authorization: each campaign needs its own sealed authorization manifest (scripts/x2_a6.py seal).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import UTC, datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
import pin_x2_a5  # noqa: E402  (frozen by A5; its check re-verifies A5, A4, A3, A2, X2 Freeze 1, v5, X1, A1)
import x2_a6 as A5  # noqa: E402  (A6 driver; alias kept so this file diffs minimally against pin_x2_a5.py)

MANIFEST = A5.MANIFEST
CANDIDATE = REPO / "reports" / "x2_a6" / "A6_CANDIDATE_SHA256.json"


def earlier_problems() -> list[str]:
    return [f"A5 chain: {x}" for x in pin_x2_a5.check()]


def manifest(kind: str) -> dict:
    return {"kind": kind, "created_utc": datetime.now(UTC).isoformat(),
            "files": {r: A5.sha(REPO / r) for r in A5.FILES},
            "earlier_manifests_sha256": {r: A5.sha(REPO / r) for r in A5.EARLIER},
            "changes": "A5's operational pre-authorization with (1) the changeover flag check corrected to the frozen "
                       "start template's shared flags plus the platform's own EXTRA flags, (2) scope g0m1 alone once "
                       "g0m0 is complete, (3) A6 identity (paths, tokens, lock); the frozen functions run with the "
                       "frozen arguments",
            "unchanged": "every byte of every earlier artifact; the frozen drivers and their gates, tokens, pins, "
                         "ordering, block runner, single-rerun rule (owner-only, never used by A5), budget and "
                         "server-identity stops; all scientific parameters, the threshold, hypotheses and analysis",
            "seal_token": A5.SEAL_TOKEN}


def check(path: Path | None = None) -> list[str]:
    return earlier_problems() + A5.a6_freeze_problems(path)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--candidate", action="store_true")
    g.add_argument("--write", action="store_true")
    g.add_argument("--check", action="store_true")
    a = ap.parse_args()
    if a.check:
        p = check()
        print("X2 Amendment A6 artifacts match their pins" if not p else "MISMATCH:\n  " + "\n  ".join(p))
        return 0 if not p else 1
    p = earlier_problems()
    if p:
        print("REFUSED (an earlier freeze does not verify):\n  " + "\n  ".join(p), file=sys.stderr)
        return 3
    if a.candidate:
        CANDIDATE.parent.mkdir(parents=True, exist_ok=True)
        CANDIDATE.write_text(json.dumps(manifest("X2 Amendment A6 CANDIDATE (non-binding)"), indent=1) + "\n")
        print(f"wrote {CANDIDATE.relative_to(REPO)}")
        return 0
    if os.environ.get("QUOTASHIFT_APPROVED") != A5.AMEND_TOKEN:
        print(f"REFUSED: needs QUOTASHIFT_APPROVED={A5.AMEND_TOKEN} (owner approval)", file=sys.stderr)
        return 3
    if MANIFEST.exists():
        print(f"refusing to overwrite {MANIFEST.relative_to(REPO)} (frozen)", file=sys.stderr)
        return 3
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps(manifest("X2 Amendment A6 (A5 changeover-check correction)"), indent=1) + "\n")
    print(f"pinned {len(A5.FILES)} files -> {MANIFEST.relative_to(REPO)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
