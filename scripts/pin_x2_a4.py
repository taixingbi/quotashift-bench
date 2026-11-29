"""X2 Amendment A4 pinning (DRAFT): G0 wired transport. The A4 freeze is NOT made by the draft commit.

    uv run python scripts/pin_x2_a4.py --candidate     # non-binding list -> reports/x2_a4/A4_CANDIDATE_SHA256.json
    QUOTASHIFT_APPROVED=x2_amend_a4 uv run python scripts/pin_x2_a4.py --write    # A4 freeze (owner approval only)
    uv run python scripts/pin_x2_a4.py --check         # A4 manifest + A3 + A2 + X2 Freeze 1 + v5 (+ X1, A1) verify

The A4 manifest pins the amendment document, the transport overlay, its loader hook (src/quotashift/targets.py, not
pinned by any earlier manifest), this script and the offline validation. It never rewrites an earlier manifest:
--write and --check require the A3 check (which re-verifies A2, X2 Freeze 1, v5, X1, A1) and the full v5 check to
pass, and record each earlier manifest's SHA-256. The two frozen G0 target files stay pinned by X2 Freeze 1 only.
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
import pin_v5  # noqa: E402  (frozen)
import pin_x2  # noqa: E402  (frozen)
import pin_x2_a3  # noqa: E402  (frozen by A3)

from quotashift.x2 import transport_a4 as A4  # noqa: E402

MANIFEST = A4.MANIFEST
CANDIDATE = REPO / "reports" / "x2_a4" / "A4_CANDIDATE_SHA256.json"


def earlier_problems() -> list[str]:
    p = [f"v5: {x}" for x in pin_v5.check()]
    p += [f"A3: {x}" for x in pin_x2_a3.check()]   # includes A2, X2 Freeze 1, v5 dependencies, X1 + A1
    x2 = json.loads((REPO / "experiments" / "x2" / "FROZEN_SHA256.json").read_text())
    x2_files = x2.get("files", x2)
    for name, h in A4.SCOPE.items():
        rel = f"configs/targets/{name}.yaml"
        if x2_files.get(rel) != h:
            p.append(f"A4 scope pin for {rel} differs from X2 Freeze 1")
    return p


def manifest(kind: str) -> dict:
    return {"kind": kind, "created_utc": datetime.now(UTC).isoformat(),
            "files": {r: pin_x2.sha(r) for r in A4.FILES},
            "earlier_manifests_sha256": {r: A4._sha(REPO / r) for r in A4.EARLIER},
            "overlay": {"field": "backend_url", "from": A4.FROZEN_URL, "to": A4.WIRED_URL,
                        "targets_and_frozen_sha256": A4.SCOPE},
            "activation": f"{A4.ENV}={A4.AMENDMENT}; required for x2-g0-* (unset -> refused); "
                          f"{A4.SSH_ENV}, when set, must resolve to {A4.WIRED_HOST}",
            "unchanged": "every byte of the v5, X2 Freeze 1, X2-A2, X2-A3, X1, A1 artifacts incl. both G0 target "
                         "files; models, revisions, vLLM flags, max_model_len, prompts, request shapes, token "
                         "counts and counters, seeds, arrival laws, rates, SLOs, thresholds, gates, hypotheses, "
                         "analysis; G1 targets; host gpu-node-2 (RTX 3090)"}


def check(path: Path = MANIFEST) -> list[str]:
    return earlier_problems() + A4.freeze_problems(path)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--candidate", action="store_true")
    g.add_argument("--write", action="store_true")
    g.add_argument("--check", action="store_true")
    a = ap.parse_args()
    if a.check:
        p = check()
        print("X2 Amendment A4 artifacts match their pins" if not p else "MISMATCH:\n  " + "\n  ".join(p))
        return 0 if not p else 1
    p = earlier_problems()
    if p:
        print("REFUSED (an earlier freeze does not verify):\n  " + "\n  ".join(p), file=sys.stderr)
        return 3
    if a.candidate:
        CANDIDATE.parent.mkdir(parents=True, exist_ok=True)
        CANDIDATE.write_text(json.dumps(manifest("X2 Amendment A4 CANDIDATE (non-binding)"), indent=1) + "\n")
        print(f"wrote {CANDIDATE.relative_to(REPO)}")
        return 0
    if os.environ.get("QUOTASHIFT_APPROVED") != "x2_amend_a4":
        print("REFUSED: needs QUOTASHIFT_APPROVED=x2_amend_a4 (owner approval)", file=sys.stderr)
        return 3
    if MANIFEST.exists():
        print(f"refusing to overwrite {MANIFEST.relative_to(REPO)} (frozen)", file=sys.stderr)
        return 3
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps(manifest("X2 Amendment A4 (G0 wired transport)"), indent=1) + "\n")
    print(f"pinned {len(A4.FILES)} files -> {MANIFEST.relative_to(REPO)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
