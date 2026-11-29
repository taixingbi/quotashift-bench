"""X2 Amendment A5 pinning: owner pre-authorization of G0 stages (docs/PROTOCOL_X2_AMENDMENT_A5.md).

    uv run python scripts/pin_x2_a5.py --candidate     # non-binding list -> reports/x2_a5/A5_CANDIDATE_SHA256.json
    QUOTASHIFT_APPROVED=x2_amend_a5 uv run python scripts/pin_x2_a5.py --write    # A5 freeze (owner approval only)
    uv run python scripts/pin_x2_a5.py --check         # A5 manifest + A4 + A3 + A2 + X2 Freeze 1 + v5 (+ X1, A1)

The A5 manifest pins the amendment document, the A5 driver, this script and the A5 tests, and records the SHA-256 of
every earlier manifest (v5, X2 Freeze 1, A2, A3, X1, A1, A4). It never rewrites an earlier manifest. A frozen A5 is
not an authorization: each campaign needs its own sealed authorization manifest (scripts/x2_a5.py seal).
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
import pin_x2_a4  # noqa: E402  (frozen by A4; its check re-verifies A3, A2, X2 Freeze 1, v5, X1, A1)
import x2_a5 as A5  # noqa: E402

MANIFEST = A5.MANIFEST
CANDIDATE = REPO / "reports" / "x2_a5" / "A5_CANDIDATE_SHA256.json"


def earlier_problems() -> list[str]:
    return [f"A4 chain: {x}" for x in pin_x2_a4.check()]


def manifest(kind: str) -> dict:
    return {"kind": kind, "created_utc": datetime.now(UTC).isoformat(),
            "files": {r: A5.sha(REPO / r) for r in A5.FILES},
            "earlier_manifests_sha256": {r: A5.sha(REPO / r) for r in A5.EARLIER},
            "changes": "only how the owner's per-stage confirmation is given: a sealed one-time authorization "
                       "manifest replaces the interactive TTY 'yes' of x2_qualify / x2_stage / x2_a2_stage (and x2_a3 "
                       "around them) for the steps it names; the frozen functions run with the frozen arguments",
            "unchanged": "every byte of every earlier artifact; the frozen drivers and their gates, tokens, pins, "
                         "ordering, block runner, single-rerun rule (owner-only, never used by A5), budget and "
                         "server-identity stops; all scientific parameters, the threshold, hypotheses and analysis",
            "seal_token": A5.SEAL_TOKEN}


def check(path: Path | None = None) -> list[str]:
    return earlier_problems() + A5.a5_freeze_problems(path)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--candidate", action="store_true")
    g.add_argument("--write", action="store_true")
    g.add_argument("--check", action="store_true")
    a = ap.parse_args()
    if a.check:
        p = check()
        print("X2 Amendment A5 artifacts match their pins" if not p else "MISMATCH:\n  " + "\n  ".join(p))
        return 0 if not p else 1
    p = earlier_problems()
    if p:
        print("REFUSED (an earlier freeze does not verify):\n  " + "\n  ".join(p), file=sys.stderr)
        return 3
    if a.candidate:
        CANDIDATE.parent.mkdir(parents=True, exist_ok=True)
        CANDIDATE.write_text(json.dumps(manifest("X2 Amendment A5 CANDIDATE (non-binding)"), indent=1) + "\n")
        print(f"wrote {CANDIDATE.relative_to(REPO)}")
        return 0
    if os.environ.get("QUOTASHIFT_APPROVED") != A5.AMEND_TOKEN:
        print(f"REFUSED: needs QUOTASHIFT_APPROVED={A5.AMEND_TOKEN} (owner approval)", file=sys.stderr)
        return 3
    if MANIFEST.exists():
        print(f"refusing to overwrite {MANIFEST.relative_to(REPO)} (frozen)", file=sys.stderr)
        return 3
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps(manifest("X2 Amendment A5 (owner stage pre-authorization)"), indent=1) + "\n")
    print(f"pinned {len(A5.FILES)} files -> {MANIFEST.relative_to(REPO)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
