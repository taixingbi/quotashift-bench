"""scripts/evidence_backup.py: same-device refusal and verification failure modes (offline; temp dirs only)."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts"))

import evidence_backup as EB  # noqa: E402


def test_refuses_a_destination_on_the_repository_device(tmp_path: Path) -> None:
    same = REPO / ".pytest_cache"                      # same device as the repository
    same.mkdir(exist_ok=True)
    with pytest.raises(SystemExit, match="same device"):
        EB.backup(same)
    with pytest.raises(SystemExit, match="not a mounted directory"):
        EB.backup(tmp_path / "absent")


def _package(tmp_path: Path) -> tuple[Path, dict]:
    src = tmp_path / "src"
    subprocess.run(["git", "init", "-q", str(src)], check=True)
    (src / "a.txt").write_text("evidence\n")
    subprocess.run(["git", "-C", str(src), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(src), "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "x"],
                   check=True)
    pkg = tmp_path / "pkg"
    (pkg / "repo" / "d").mkdir(parents=True)
    subprocess.run(["git", "-C", str(src), "bundle", "create", str(pkg / "repo.bundle"), "--all"], check=True,
                   capture_output=True)
    f = pkg / "repo" / "d" / "f.bin"
    f.write_bytes(b"\x00raw run data")
    recs = EB.hash_tree(pkg, ["repo/d/f.bin"])
    return pkg, recs


def test_verify_passes_then_detects_tamper_missing_and_extra(tmp_path: Path) -> None:
    pkg, recs = _package(tmp_path)
    assert EB.verify(pkg, recs)["ok"] is True
    (pkg / "repo" / "d" / "f.bin").write_bytes(b"\x00raw run dat4")          # same size, different content
    v = EB.verify(pkg, recs)
    assert not v["ok"] and v["hash_or_size_mismatch"] == ["repo/d/f.bin"]
    (pkg / "repo" / "d" / "f.bin").unlink()
    v = EB.verify(pkg, recs)
    assert not v["ok"] and v["missing"] == ["repo/d/f.bin"]
    pkg2, recs2 = _package(tmp_path / "two")
    (pkg2 / "repo" / "stray.txt").write_text("x")
    v = EB.verify(pkg2, recs2)
    assert not v["ok"] and v["unexpected_files"] == ["repo/stray.txt"]


def test_verify_only_is_read_only(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """--verify-only must never write into the package (the backup drive is not modified after creation)."""
    pkg, recs = _package(tmp_path)
    (pkg / "MANIFEST.json").write_text(json.dumps({"files": recs}))
    before = {str(f): (f.stat().st_mtime_ns, f.read_bytes()) for f in pkg.rglob("*") if f.is_file()}
    monkeypatch.setattr(sys, "argv", ["evidence_backup.py", "--verify-only", str(pkg)])
    assert EB.main() == 0
    after = {str(f): (f.stat().st_mtime_ns, f.read_bytes()) for f in pkg.rglob("*") if f.is_file()}
    assert after == before and not (pkg / "DEST_SHA256SUMS").exists()
