"""X2 final analysis provenance: SHA-256 manifest of the inputs, code and outputs of the final analysis.

    uv run python scripts/x2_final_manifest.py --write    # -> reports/x2/final/PROVENANCE_SHA256.json (write-once)
    uv run python scripts/x2_final_manifest.py --check    # re-hash everything listed; exit 1 on any difference
    uv run python scripts/x2_final_manifest.py --write --file reports/x2/final/PROVENANCE_SHA256_CLOSEOUT.json
                                                          # closeout snapshot (adds the closeout artifacts)
The first manifest (PROVENANCE_SHA256.json, at 82d6a85) is a historical record. Its --check reports exactly three
changed files: the two drafts revised after the closeout review (FINAL_PAPER_STATISTICAL_REVIEW.md) and this script
(the --file option). Everything else it lists is unchanged.

Inputs: the 16 main-cell reports (manifest.json, summary.csv, prerun_cache_reset.json), every main run directory's
files, each platform's QUALIFICATION / RATES / phase pins / stage logs, and the frozen manifests. Code: the frozen
analysis, its v5 dependencies, the protocol and every final-analysis script. Outputs: ANALYSIS_X2.*, the audit, the
spec verification, descriptives, tables, figures and the final documents.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
import v5_analysis as va  # noqa: E402  (frozen; run-dir resolver)

OUT = REPO / "reports" / "x2" / "final" / "PROVENANCE_SHA256.json"
PLATS = ("g0m0", "g0m1", "g1m0", "g1m1")
CODE = ("docs/PROTOCOL_X2_DRAFT.md", "scripts/x2_analysis.py", "scripts/v5_analysis.py", "scripts/build_x2.py",
        "scripts/v4_posthoc_slot_time.py", "scripts/v5_fcfs_predictions.py", "scripts/x2_final_audit.py",
        "scripts/x2_final_descriptive.py", "scripts/x2_final_manifest.py")
FROZEN = ("experiments/v5/FROZEN_SHA256.json", "experiments/x2/FROZEN_SHA256.json",
          "experiments/x2_a2/AMENDMENT_A2_SHA256.json", "experiments/x2_a3/AMENDMENT_A3_SHA256.json",
          "experiments/x2_a4/AMENDMENT_A4_SHA256.json", "experiments/x2_a5/AMENDMENT_A5_SHA256.json",
          "experiments/x2_a6/AMENDMENT_A6_SHA256.json")
OUTPUTS = ("reports/x2/ANALYSIS_X2.json", "reports/x2/ANALYSIS_X2.md", "reports/x2/final/ANALYSIS_SPEC_VERIFICATION.md",
           "reports/x2/final/FINAL_EVIDENCE_AUDIT.json", "reports/x2/final/FINAL_EVIDENCE_AUDIT_MACHINE.md",
           "reports/x2/final/FINAL_EVIDENCE_AUDIT.md", "reports/x2/final/FINAL_STATISTICAL_ANALYSIS.md",
           "reports/x2/final/PAPER_RESULTS_DISCUSSION.md", "reports/x2/final/DESCRIPTIVE_X2.json",
           "reports/x2/final/tables/cells_primary.csv", "reports/x2/final/tables/x2a_decomposition_ms.csv",
           "reports/x2/final/tables/contrasts_descriptive.csv", "reports/x2/final/figures/fig1_forest_ttft_ratio.png",
           "reports/x2/final/figures/fig2_x2a_decomposition.png")
CLOSEOUT = ("scripts/evidence_backup.py", "scripts/x2_v5_operating_point.py", "reports/x2/final/V5_X2_OPERATING_POINT.md",
            "reports/x2/final/V5_X2_OPERATING_POINT.json", "reports/x2/final/tables/v5_x2_operating_point.csv",
            "reports/x2/final/FINAL_PAPER_STATISTICAL_REVIEW.md", "reports/x2/final/FINAL_CLOSEOUT.md",
            "reports/x2/final/PROVENANCE_SHA256.json", "reports/backup/EVIDENCE_BACKUP_20261130.json",
            "reports/backup/EVIDENCE_BACKUP_20261130.md", "docs/X2_AWS_CLOSEOUT_COST_AUDIT.md")


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def rel(p: Path) -> str:
    return str(p.resolve().relative_to(REPO))


def inputs() -> list[Path]:
    out: list[Path] = []
    for p in PLATS:
        for f in ("QUALIFICATION.json", "RATES.json", "PHASE_PINS.json"):
            out.append(REPO / "experiments" / "x2" / p / f)
        out.append(REPO / "experiments" / "x2_a2" / p / "PHASE_PINS.json")
        for ph in ("calA", "main"):
            out.append(REPO / "reports" / "x2" / p / ph / "STAGE_LOG.json")
        for rep in sorted((REPO / "reports" / "x2" / p / "main").glob(f"x2_{p}_X2*")):
            out += [rep / "manifest.json", rep / "summary.csv", rep / "prerun_cache_reset.json"]
            for d in sorted({va._resolve_run(x) for x in pd.read_csv(rep / "summary.csv", usecols=["run_dir"]).run_dir}):
                out += sorted(f for f in d.rglob("*") if f.is_file())
    return out


def build(closeout: bool = False) -> dict:
    groups = {"code": [REPO / c for c in CODE], "frozen_manifests": [REPO / c for c in FROZEN],
              "inputs": inputs(), "outputs": [REPO / c for c in OUTPUTS]}
    if closeout:
        groups["closeout"] = [REPO / c for c in CLOSEOUT]
    missing = [rel(f) for fs in groups.values() for f in fs if not f.is_file()]
    if missing:
        raise SystemExit(f"missing: {missing[:5]}")
    return {"kind": "X2 final analysis provenance", "created_utc": datetime.now(UTC).isoformat(),
            "git_head": subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO, capture_output=True,
                                       text=True).stdout.strip(),
            "commands": ["uv run python scripts/x2_final_audit.py",
                         "uv run python scripts/x2_analysis.py --reports reports/x2 --experiments experiments/x2 "
                         "--out reports/x2",
                         "uv run python scripts/x2_final_descriptive.py"],
            "counts": {k: len(v) for k, v in groups.items()},
            "files": {k: {rel(f): sha(f) for f in v} for k, v in groups.items()}}


def check(path: Path = OUT) -> list[str]:
    m = json.loads(path.read_text())
    bad = []
    for fs in m["files"].values():
        for r, h in fs.items():
            f = REPO / r
            if not f.is_file():
                bad.append(f"missing {r}")
            elif sha(f) != h:
                bad.append(f"changed {r}")
    return bad


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--write", action="store_true")
    g.add_argument("--check", action="store_true")
    ap.add_argument("--file", default=str(OUT), help="manifest path (default: the original final-analysis manifest)")
    a = ap.parse_args()
    out = Path(a.file).resolve()
    if a.check:
        bad = check(out)
        print("provenance OK" if not bad else "MISMATCH:\n  " + "\n  ".join(bad[:30]))
        return 0 if not bad else 1
    if out.exists():
        print(f"refusing to overwrite {rel(out)} (write-once)", file=sys.stderr)
        return 3
    m = build(closeout=out != OUT)
    out.write_text(json.dumps(m, indent=1) + "\n")
    print(f"wrote {rel(out)}: {m['counts']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
