"""Off-machine evidence backup: copy, then independently verify (owner "Final Research Closeout", P0, 2026-11-30).

    uv run python scripts/evidence_backup.py --dest /Volumes/<drive>       # copy + verify (write-once package)
    uv run python scripts/evidence_backup.py --verify-only <package dir>   # re-verify (read-only) an existing package

Package <dest>/quotashift-evidence-<UTC date>/:
  repo/<path>                 every git-ignored file of the repository except regenerable caches (.venv, __pycache__,
                              .mypy_cache, .ruff_cache, .pytest_cache, .terraform/, node_modules, .DS_Store): raw
                              X2 (G0 and G1) / X1 / v5 results and reports, the G1 S3 mirror, CloudWatch exports,
                              qualification segments, A5/A6 raw step logs, Terraform state / plans / local tfvars
  home/QuotaShift-backups/    the existing archives (v5 stages, Terraform state copies)
  home/.quotashift/           the A5/A6 live audit logs (lock files excluded)
  repo.bundle                 `git bundle --all`: every committed record and its history
  SOURCE_SHA256SUMS           hashed from the SOURCE before copying
  DEST_SHA256SUMS             hashed from the COPY afterwards (independent read)
  VERIFICATION.json           counts, bytes, hash and mtime comparison; old-manifest comparison

Sources are only read. Copies use shutil.copy2 (content, mode, timestamps). The package directory must not exist
(write-once). Nothing is uploaded anywhere; the destination is a local path chosen by the owner.
The repository receives only reports/backup/EVIDENCE_BACKUP_<date>.json: relative names, sizes, SHA-256 and the
verification summary (never file contents, never the destination's identity beyond the volume name).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
from datetime import UTC, datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
HOME = Path.home()
EXCLUDE_PARTS = {".venv", "__pycache__", ".mypy_cache", ".ruff_cache", ".pytest_cache", ".terraform", "node_modules"}
OLD_MANIFEST = REPO / "reports" / "backup" / "BACKUP_MANIFEST.json"


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def git(*a: str) -> str:
    return subprocess.run(["git", *a], cwd=REPO, capture_output=True, text=True, check=True).stdout


def sources() -> dict[str, Path]:
    """package-relative path -> source file."""
    out: dict[str, Path] = {}
    for r in git("ls-files", "--others", "--ignored", "--exclude-standard", "-z").split("\0"):
        if not r or set(Path(r).parts) & EXCLUDE_PARTS or r.endswith(".DS_Store"):
            continue
        f = REPO / r
        if f.is_file() and not f.is_symlink():
            out[f"repo/{r}"] = f
    for name, root in (("QuotaShift-backups", HOME / "QuotaShift-backups"), (".quotashift", HOME / ".quotashift")):
        if root.is_dir():
            for f in sorted(root.rglob("*")):
                if f.is_file() and not f.is_symlink() and not f.name.endswith(".lock") and f.name != ".DS_Store":
                    out[f"home/{name}/{f.relative_to(root)}"] = f
    return dict(sorted(out.items()))


def old_manifest_check(src: dict[str, Path]) -> dict:
    """Every file of the 2026-11-27 backup manifest must still exist with the same hash, and be in this package."""
    if not OLD_MANIFEST.exists():
        return {"available": False}
    m = json.loads(OLD_MANIFEST.read_text())
    have = {str(p): k for k, p in src.items()}
    missing, changed, not_in_package, n = [], [], [], 0
    for s in m["sets"].values():
        for e in s["files"]:
            n += 1
            p = Path(e["path"].replace("~", str(HOME), 1)) if e["path"].startswith("~") else REPO / e["path"]
            if not p.is_file():
                missing.append(e["path"])
            elif p.stat().st_size != e["bytes"] or sha(p) != e["sha256"]:
                changed.append(e["path"])
            elif str(p) not in have:
                not_in_package.append(e["path"])
    return {"available": True, "created_utc": m.get("created_utc"), "files": n, "missing_now": missing,
            "changed_since": changed, "not_in_package": not_in_package}


def hash_tree(pkg: Path, rels: list[str]) -> dict[str, dict]:
    return {r: {"sha256": sha(pkg / r), "bytes": (pkg / r).stat().st_size, "mtime": int((pkg / r).stat().st_mtime)}
            for r in rels}


def write_sums(path: Path, recs: dict[str, dict]) -> None:
    path.write_text("".join(f"{v['sha256']}  {r}\n" for r, v in recs.items()))


def verify(pkg: Path, src_recs: dict[str, dict], *, write: bool = True) -> dict:
    """Re-hash the package against src_recs. write=False (used by --verify-only) never writes to the package."""
    rels = list(src_recs)
    dst = hash_tree(pkg, [r for r in rels if (pkg / r).is_file()])
    missing = [r for r in rels if r not in dst]
    mism = [r for r in dst if dst[r]["sha256"] != src_recs[r]["sha256"] or dst[r]["bytes"] != src_recs[r]["bytes"]]
    mtime = [r for r in dst if dst[r]["mtime"] != src_recs[r]["mtime"]]
    if write:
        write_sums(pkg / "DEST_SHA256SUMS", dst)
    on_disk = sorted(str(f.relative_to(pkg)) for f in pkg.rglob("*") if f.is_file())
    extra = [r for r in on_disk if r not in src_recs and r not in (
        "SOURCE_SHA256SUMS", "DEST_SHA256SUMS", "VERIFICATION.json", "repo.bundle", "MANIFEST.json")]
    bundle = subprocess.run(["git", "bundle", "verify", str(pkg / "repo.bundle")], cwd=REPO, capture_output=True,
                            text=True)
    return {"files_source": len(src_recs), "files_dest": len(dst), "bytes_source": sum(v["bytes"] for v in src_recs.values()),
            "bytes_dest": sum(v["bytes"] for v in dst.values()), "missing": missing, "hash_or_size_mismatch": mism,
            "mtime_mismatch": mtime, "unexpected_files": extra,
            "git_bundle_verify_ok": bundle.returncode == 0, "git_bundle_sha256": sha(pkg / "repo.bundle"),
            "ok": not missing and not mism and not mtime and not extra and bundle.returncode == 0
            and len(dst) == len(src_recs)}


def backup(dest: Path) -> tuple[Path, dict]:
    if not dest.is_dir():
        raise SystemExit(f"destination {dest} is not a mounted directory")
    if os.stat(dest).st_dev == os.stat(REPO).st_dev:
        raise SystemExit("destination is on the same device as the repository: not an off-machine backup")
    pkg = dest / f"quotashift-evidence-{datetime.now(UTC):%Y%m%d}"
    pkg.mkdir()                                               # write-once: fails if it exists
    src = sources()
    src_recs = {r: {"sha256": sha(f), "bytes": f.stat().st_size, "mtime": int(f.stat().st_mtime)} for r, f in src.items()}
    write_sums(pkg / "SOURCE_SHA256SUMS", src_recs)
    for r, f in src.items():
        t = pkg / r
        t.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(f, t)
    head = git("rev-parse", "HEAD").strip()
    subprocess.run(["git", "bundle", "create", str(pkg / "repo.bundle"), "--all"], cwd=REPO, check=True,
                   capture_output=True)
    dir_src = {(pkg / r).parent: f.parent for r, f in src.items()}                   # copied dir -> source dir
    for d in sorted(dir_src, key=lambda p: -len(p.parts)):                           # directory mtimes, deepest first
        st = dir_src[d].stat()
        os.utime(d, (st.st_atime, st.st_mtime))
    ver = verify(pkg, src_recs)
    rec = {"kind": "QuotaShift off-machine evidence backup", "created_utc": datetime.now(UTC).isoformat(),
           "package": pkg.name, "destination_volume": dest.name, "git_head": head,
           "old_manifest_comparison": old_manifest_check(src), "verification": ver,
           "groups": groups(src_recs), "files": src_recs}
    (pkg / "MANIFEST.json").write_text(json.dumps(rec, indent=1) + "\n")
    (pkg / "VERIFICATION.json").write_text(json.dumps({k: v for k, v in rec.items() if k != "files"}, indent=1) + "\n")
    return pkg, rec


def groups(recs: dict[str, dict]) -> dict[str, dict]:
    g: dict[str, dict] = {}
    for r, v in recs.items():
        p = r.split("/")
        if p[0] == "home":
            k = f"home/{p[1]}"
        elif p[1] == "results":
            k = "results/aws (G1 S3 mirror)" if p[2] == "aws" else "results/" + "_".join(p[2].split("_")[:2])
            k = "results/v5_*" if p[2].startswith("v5_") else k
        elif p[1] == "reports":
            k = f"reports/{p[2]}/{p[3]}" if p[2] == "x2" and len(p) > 4 else f"reports/{p[2]}"
        else:
            k = p[1]
        e = g.setdefault(k, {"files": 0, "bytes": 0})
        e["files"] += 1
        e["bytes"] += v["bytes"]
    return dict(sorted(g.items()))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--dest")
    g.add_argument("--verify-only")
    a = ap.parse_args()
    if a.verify_only:
        pkg = Path(a.verify_only)
        src = json.loads((pkg / "MANIFEST.json").read_text())["files"]
        ver = verify(pkg, src, write=False)                    # read-only: the package is never modified
        print(json.dumps({k: (v if not isinstance(v, list) else len(v)) for k, v in ver.items()}, indent=1))
        return 0 if ver["ok"] else 1
    pkg, rec = backup(Path(a.dest))
    out = REPO / "reports" / "backup" / f"EVIDENCE_BACKUP_{datetime.now(UTC):%Y%m%d}.json"
    out.write_text(json.dumps(rec, indent=1) + "\n")
    v = rec["verification"]
    print(f"{'VERIFIED' if v['ok'] else 'PROBLEMS'}: {v['files_dest']}/{v['files_source']} files, "
          f"{v['bytes_dest']}/{v['bytes_source']} bytes -> {pkg}; record {out.relative_to(REPO)}")
    return 0 if v["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
