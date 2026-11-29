"""X2 Amendment A4 (DRAFT): G0 wired transport. Offline; no network (HTTP intercepted), no GPU, no AWS."""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import pytest
import yaml

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts"))
import pin_x2_a4  # noqa: E402
import x2_a4_validate as V  # noqa: E402

from quotashift import targets as T  # noqa: E402
from quotashift.x2 import transport_a4 as A4  # noqa: E402

G0 = ("x2-g0-qwen", "x2-g0-mistral")


@pytest.fixture
def frozen(tmp_path, monkeypatch):
    """A temporary A4 manifest (never the real freeze)."""
    p = tmp_path / "AMENDMENT_A4_SHA256.json"
    p.write_text(json.dumps(pin_x2_a4.manifest("test")))
    monkeypatch.setattr(A4, "MANIFEST", p)
    monkeypatch.delenv(A4.SSH_ENV, raising=False)
    return p


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch):
    monkeypatch.delenv(A4.ENV, raising=False)


def test_frozen_g0_target_files_unedited_and_scope_matches_x2_freeze():
    x2 = json.loads((REPO / "experiments/x2/FROZEN_SHA256.json").read_text())
    x2 = x2.get("files", x2)
    for n in G0:
        rel = f"configs/targets/{n}.yaml"
        assert A4.SCOPE[n] == x2[rel] == A4._sha(REPO / rel)
        assert yaml.safe_load((REPO / rel).read_text())["backend_url"] == A4.FROZEN_URL
    assert not pin_x2_a4.earlier_problems()


@pytest.mark.parametrize("name", G0)
def test_forgotten_override_fails_closed(name):
    with pytest.raises(A4.TransportRefused, match="Wi-Fi"):
        T.load_target(name)


@pytest.mark.parametrize("value", ["X2-A3", "x2-a4", "1", ""])
def test_unknown_value_refused_for_every_target(monkeypatch, value):
    monkeypatch.setenv(A4.ENV, value)
    for n in (*G0, "x2-g1-qwen", "selfhost"):
        with pytest.raises(A4.TransportRefused, match="not a known transport"):
            T.load_target(n)


@pytest.mark.parametrize("name", G0)
def test_activation_without_a4_freeze_refused(monkeypatch, tmp_path, name):
    monkeypatch.setattr(A4, "MANIFEST", tmp_path / "missing.json")
    monkeypatch.setenv(A4.ENV, A4.AMENDMENT)
    with pytest.raises(A4.TransportRefused, match="freeze has not been made"):
        T.load_target(name)


@pytest.mark.parametrize("name", G0)
def test_overlay_changes_only_backend_url(frozen, monkeypatch, name):
    monkeypatch.setenv(A4.ENV, A4.AMENDMENT)
    eff = T.load_target(name).model_dump()
    raw = T.TargetProfile(**yaml.safe_load((T.TARGETS_DIR / f"{name}.yaml").read_text())).model_dump()
    assert eff["backend_url"] == A4.WIRED_URL
    assert {k for k in raw if raw[k] != eff[k]} == {"backend_url"}


def test_active_target_resolves_overlay(frozen, monkeypatch):
    monkeypatch.setenv(A4.ENV, A4.AMENDMENT)
    monkeypatch.setenv("QUOTASHIFT_TARGET", "x2-g0-mistral")
    assert T.active_target().backend_url == A4.WIRED_URL


@pytest.mark.parametrize("value", [None, "X2-A4"])
def test_other_targets_unchanged(monkeypatch, value):
    if value:
        monkeypatch.setenv(A4.ENV, value)
    for n in T.list_targets():
        if n in A4.SCOPE:
            continue
        assert T.load_target(n) == T.TargetProfile(**yaml.safe_load((T.TARGETS_DIR / f"{n}.yaml").read_text()))


def test_tampered_target_file_refused(frozen, monkeypatch, tmp_path):
    d = tmp_path / "targets"
    d.mkdir()
    src = (T.TARGETS_DIR / "x2-g0-qwen.yaml").read_text()
    (d / "x2-g0-qwen.yaml").write_text(src.replace("max_model_len: 4096", "max_model_len: 2048"))
    monkeypatch.setenv(A4.ENV, A4.AMENDMENT)
    with pytest.raises(A4.TransportRefused, match="differs from its X2 Freeze 1 pin"):
        T.load_target("x2-g0-qwen", d)
    shutil.copy(T.TARGETS_DIR / "x2-g0-qwen.yaml", d / "x2-g0-qwen.yaml")
    assert T.load_target("x2-g0-qwen", d).backend_url == A4.WIRED_URL


def test_changed_a4_file_after_freeze_refused(frozen, monkeypatch):
    m = json.loads(frozen.read_text())
    m["files"]["src/quotashift/x2/transport_a4.py"] = "0" * 64
    frozen.write_text(json.dumps(m))
    monkeypatch.setenv(A4.ENV, A4.AMENDMENT)
    with pytest.raises(A4.TransportRefused, match="changed since the A4 freeze"):
        T.load_target("x2-g0-qwen")


@pytest.mark.parametrize(("resolved", "ok"), [(A4.WIRED_HOST, True), ("192.168.86.176", False), (None, False)])
def test_ssh_host_must_resolve_to_wired(frozen, monkeypatch, resolved, ok):
    monkeypatch.setenv(A4.ENV, A4.AMENDMENT)
    monkeypatch.setenv(A4.SSH_ENV, "some-alias")
    monkeypatch.setattr(A4, "ssh_hostname", lambda _a: resolved)
    if ok:
        assert T.load_target("x2-g0-qwen").backend_url == A4.WIRED_URL
    else:
        with pytest.raises(A4.TransportRefused, match="QUOTASHIFT_X2_SSH_HOST"):
            T.load_target("x2-g0-qwen")


def test_ssh_g_parses_explicit_wired_destination():
    assert A4.ssh_hostname(f"user@{A4.WIRED_HOST}") == A4.WIRED_HOST


def test_execution_paths_contact_only_the_wired_host():
    rows: list[dict] = []
    V.sec_paths(rows)
    bad = [r for r in rows if not r["ok"]]
    assert len(rows) >= 15 and not bad, bad


def test_forgotten_override_refuses_after_approval_before_any_request():
    rows: list[dict] = []
    V.sec_ordering(rows)
    bad = [r for r in rows if not r["ok"]]
    assert len(rows) == 6 and not bad, bad


def test_counters_unchanged_under_a4():
    rows: list[dict] = []
    V.sec_counters(rows)
    assert rows and all(r["ok"] for r in rows), rows


def test_post_run_audit(tmp_path):
    for sub, u in (("w", A4.WIRED_URL), ("f", A4.FROZEN_URL)):
        (tmp_path / sub).mkdir()
        (tmp_path / sub / "manifest.json").write_text(json.dumps({"backend_info": {"base_url": u}}))
    assert not V.audit([tmp_path / "w"])
    assert V.audit([tmp_path / "f"]) and V.audit([tmp_path])
    assert V.audit([tmp_path / "empty_missing_dir_is_not_a_pass"]) == ["no run manifests with a base_url found"]


def test_pin_write_requires_owner_token(monkeypatch, capsys):
    monkeypatch.delenv("QUOTASHIFT_APPROVED", raising=False)
    monkeypatch.setattr(sys, "argv", ["pin_x2_a4.py", "--write"])
    before = A4.MANIFEST.read_bytes() if A4.MANIFEST.exists() else None   # frozen 2026-11-29 (babfd44)
    assert pin_x2_a4.main() == 3
    assert "x2_amend_a4" in capsys.readouterr().err
    assert (A4.MANIFEST.read_bytes() if A4.MANIFEST.exists() else None) == before


def test_manifest_covers_a4_files_and_earlier_manifests():
    m = pin_x2_a4.manifest("t")
    assert set(m["files"]) == set(A4.FILES)
    assert set(m["earlier_manifests_sha256"]) == set(A4.EARLIER)
    assert m["overlay"] == {"field": "backend_url", "from": A4.FROZEN_URL, "to": A4.WIRED_URL,
                            "targets_and_frozen_sha256": A4.SCOPE}
