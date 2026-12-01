"""Verify a QuotaShift SHA-256 provenance manifest (read-only; no network, no GPU, no AWS).

Usage (from the repository root):
    uv run python paper/scripts/verify_provenance.py reports/x2/final/PROVENANCE_SHA256_FINAL.json

The manifest's ``files`` block maps groups (code, inputs, outputs, ...) to ``{path: sha256}``.
Exit status 0 only if every listed file exists and matches.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from typing import Any


def _pairs(node: Any) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    if isinstance(node, dict):
        for key, value in node.items():
            if isinstance(value, str) and len(value) == 64 and ("/" in key or "." in key):
                out.append((key, value))
            else:
                out.extend(_pairs(value))
    elif isinstance(node, list):
        for item in node:
            out.extend(_pairs(item))
    return out


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__)
        return 2
    manifest = json.loads(Path(argv[1]).read_text())
    ok, bad, missing = 0, [], []
    for path, digest in _pairs(manifest.get("files", {})):
        p = Path(path)
        if not p.exists():
            missing.append(path)
        elif hashlib.sha256(p.read_bytes()).hexdigest() == digest:
            ok += 1
        else:
            bad.append(path)
    print(f"{argv[1]}: ok {ok}, mismatched {len(bad)}, missing {len(missing)}")
    for path in bad[:20]:
        print(f"  MISMATCH {path}")
    for path in missing[:20]:
        print(f"  MISSING  {path}")
    return 0 if not bad and not missing else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
