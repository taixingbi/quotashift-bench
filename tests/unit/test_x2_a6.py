"""X2 Amendment A6 (= A6 + corrected changeover check + g0m1-only scope): all A6 tests, ported, plus the A6 changes.
Equivalence with the frozen drivers, fail-closed authorization,
one-time consumption, revocation, expiry, concurrency, stop/no-retry orchestration. Offline: no server, no ssh."""

from __future__ import annotations

import builtins
import json
import subprocess
import sys
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts"))

import build_x2  # noqa: E402
import x2_a6 as A6  # noqa: E402

QWEN = build_x2.PLATFORMS["g0m0"]["model"]
START = 1795980370.21


# ------------------------------------------------------------------------------------------------ equivalence
class _TTY:
    """Test-only stand-in for an operator terminal, used to drive the FROZEN main() for comparison."""
    def isatty(self) -> bool:
        return True


def _target(plat: str = "g0m0") -> SimpleNamespace:
    return SimpleNamespace(name="x2-g0-qwen" if plat == "g0m0" else "x2-g0-mistral",
                           model=build_x2.PLATFORMS[plat]["model"], backend_url=A6.A4.WIRED_URL)


@pytest.fixture
def fake_http(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    import httpx
    calls: list[str] = []

    def get(url: str, timeout: float = 0) -> SimpleNamespace:  # noqa: ARG001
        calls.append(url)
        return SimpleNamespace(text=f"process_start_time_seconds {START}\n")
    monkeypatch.setattr(httpx, "get", get)
    return calls


def _drive_frozen(monkeypatch: pytest.MonkeyPatch, mod, argv: list[str]) -> int:  # noqa: ANN001
    monkeypatch.setattr(sys, "argv", argv)
    monkeypatch.setattr(sys, "stdin", _TTY())
    monkeypatch.setattr(builtins, "input", lambda prompt="": "yes")
    monkeypatch.delenv("QUOTASHIFT_IN_VPC_RUNNER", raising=False)
    return mod.main()


@pytest.mark.parametrize("plat", ["g0m0", "g0m1"])
def test_calA_stage_equals_frozen_main(monkeypatch: pytest.MonkeyPatch, fake_http: list[str], plat: str) -> None:
    import x2_stage as xs

    import quotashift.targets as qt
    rec: list[tuple] = []
    monkeypatch.setattr(qt, "active_target", lambda: _target(plat))
    monkeypatch.setattr(xs, "live_problems", lambda *a, **k: rec.append(("lp", a, k)) or [])

    def run_stage(*a, **k):  # noqa: ANN002, ANN003
        k = dict(k)
        k["server_start_fn"] = k["server_start_fn"]()
        k["target"] = vars(k["target"])
        rec.append(("run", a, k))
        return 0
    monkeypatch.setattr(xs, "run_stage", run_stage)
    assert _drive_frozen(monkeypatch, xs, ["x2_stage.py", "--platform", plat, "--phase", "calA", "--live"]) == 0
    frozen, rec[:] = list(rec), []
    assert A6.live_calA(plat) == 0
    assert rec == frozen and len(frozen) == 2
    assert frozen[0][2]["interactive_ok"] is True and frozen[1][2]["server_start_fn"] == START


@pytest.mark.parametrize("plat", ["g0m0", "g0m1"])
def test_main_stage_equals_frozen_main(monkeypatch: pytest.MonkeyPatch, fake_http: list[str], plat: str) -> None:
    import x2_a2_stage as xa

    import quotashift.targets as qt
    rec: list[tuple] = []
    monkeypatch.setattr(qt, "active_target", lambda: _target(plat))
    monkeypatch.setattr(xa, "live_problems", lambda *a, **k: rec.append(("lp", a, k)) or [])

    def run(*a, **k):  # noqa: ANN002, ANN003
        k = dict(k)
        k["server_start_fn"] = k["server_start_fn"]()
        k["target"] = vars(k["target"])
        rec.append(("run", a, k))
        return 0
    monkeypatch.setattr(xa, "run", run)
    assert _drive_frozen(monkeypatch, xa, ["x2_a2_stage.py", "--platform", plat, "--live"]) == 0
    frozen, rec[:] = list(rec), []
    assert A6.live_main(plat) == 0
    assert rec == frozen and len(frozen) == 2


def test_qualify_equals_frozen_main(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    import x2_qualify as xq
    import x2_stage

    import quotashift.targets as qt
    rec: list[tuple] = []
    monkeypatch.setattr(qt, "active_target", lambda: _target("g0m1"))
    monkeypatch.setattr(xq, "live_problems", lambda plat: rec.append(("lp", plat)) or [])
    monkeypatch.setattr(x2_stage, "boundary_config", lambda plat, mode: rec.append(("bc", plat, mode)) or {"b": 1})
    monkeypatch.setattr(xq.snap, "taker", lambda cfg: rec.append(("taker", cfg)) or "TAKE")

    class Live:
        def __init__(self, base: str, model: str) -> None:
            rec.append(("live", base, model))
    monkeypatch.setattr(xq, "Live", Live)

    def qualify(io, take, plat):  # noqa: ANN001, ANN202
        rec.append(("q", type(io).__name__, take, plat))
        return {"platform": plat, "status": "pass", "segments": {"q0": [1], "q1": [2]}}
    monkeypatch.setattr(xq, "qualify", qualify)
    outs = []
    for i, call in enumerate((lambda: _drive_frozen(monkeypatch, xq, ["x2_qualify.py", "--platform", "g0m1", "--live"]),
                              lambda: A6.live_qualify("g0m1"))):
        root = tmp_path / str(i)
        monkeypatch.setattr(xq, "REPO", root)
        monkeypatch.setattr(xq, "X2", root / "experiments" / "x2")
        rec.clear()
        assert call() == 0
        outs.append((list(rec), sorted((p.relative_to(root).as_posix(), p.read_bytes())
                                       for p in root.rglob("*") if p.is_file())))
    assert outs[0] == outs[1]
    assert [f for f, _ in outs[0][1]] == ["experiments/x2/g0m1/QUALIFICATION.json",
                                          "reports/x2/g0m1/qualification/segments.json"]


def test_frozen_main_without_tty_still_refuses(monkeypatch: pytest.MonkeyPatch) -> None:
    """A6 leaves the frozen behaviour intact: no TTY and no in-VPC token -> the frozen driver refuses."""
    import x2_stage as xs
    monkeypatch.setattr(sys, "argv", ["x2_stage.py", "--platform", "g0m0", "--phase", "calA", "--live"])
    monkeypatch.setattr(sys, "stdin", SimpleNamespace(isatty=lambda: False))
    monkeypatch.delenv("QUOTASHIFT_IN_VPC_RUNNER", raising=False)
    seen = {}
    monkeypatch.setattr(xs, "live_problems", lambda *a, **k: seen.update(k) or ["refused"])
    assert xs.main() == 3 and seen["interactive_ok"] is False


# ------------------------------------------------------------------------------------------------ plan
def test_plan_order_and_scope() -> None:
    s = A6.plan(["g0m0", "g0m1"], stop_server_at_end=True, revert_hygiene_at_end=False)
    ids = [x["id"] for x in s]
    assert ids[0] == "g0m0.calA.stage" and ids[-1] == "campaign.close"
    assert ids.index("g0m0.main.evidence") < ids.index("g0m1.changeover") < ids.index("g0m1.qualify")
    assert {x["token"] for x in s if x["token"]} == {
        "x2_cal_g0m0", "x2a2_freeze_main_g0m0", "x2a2_main_g0m0", "x2_qual_g0m1", "x2_freeze_calA_g0m1",
        "x2_cal_g0m1", "x2a2_freeze_main_g0m1", "x2a2_main_g0m1"}
    assert all("--rerun" not in (x["argv"] or []) for x in s)
    assert any("x2_a3.py" in (x["argv"] or [""])[0] for x in s if x["platform"] == "g0m1")
    assert not any("x2_a3.py" in (x["argv"] or [""])[0] for x in s if x["platform"] == "g0m0")
    g1 = [x["id"] for x in A6.plan(["g0m1"], stop_server_at_end=True, revert_hygiene_at_end=True)]   # A6 change 2
    assert g1[0] == "g0m1.changeover" and g1[-1] == "campaign.close" and len(g1) == 20
    assert A6.plan(["g0m1"], stop_server_at_end=True, revert_hygiene_at_end=True) == [
        s for s in A6.plan(["g0m0", "g0m1"], stop_server_at_end=True, revert_hygiene_at_end=True)
        if s["platform"] == "g0m1"]
    for bad in (["g0m1", "g0m0"], ["g0m0", "g0m0"], [], ["g1m0"]):
        with pytest.raises(ValueError):
            A6.plan(bad, stop_server_at_end=True, revert_hygiene_at_end=False)


# ------------------------------------------------------------------------------------------------ temp repo
@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    r = tmp_path / "repo"
    for k, v in {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
                 "GIT_COMMITTER_EMAIL": "t@t"}.items():
        monkeypatch.setenv(k, v)
    monkeypatch.setattr(A6, "REPO", r)
    monkeypatch.setattr(A6, "MANIFEST", r / "experiments/x2_a6/AMENDMENT_A6_SHA256.json")
    monkeypatch.setattr(A6, "AUTH_DIR", r / "experiments/x2_a6/authorizations")
    monkeypatch.setattr(A6, "AUDIT_ROOT", r / "reports/x2_a6")
    monkeypatch.setattr(A6, "STATE", tmp_path / "state")
    monkeypatch.delenv("QUOTASHIFT_APPROVED", raising=False)
    for f in (*A6.FILES, *A6.EARLIER, "configs/targets/x2-g0-qwen.yaml", "configs/targets/x2-g0-mistral.yaml",
              "scripts/x1_g0_server.sh", "experiments/x2/g0m0/FROZEN_SCHEDULE_CALA.json",
              "experiments/x2/g0m0/FROZEN_TRACES_CALA.json"):
        (r / f).parent.mkdir(parents=True, exist_ok=True)
        (r / f).write_text(f"content of {f}\n")
    (r / "experiments/x2/g0m0/QUALIFICATION.json").write_text(json.dumps(
        {"status": "pass", "phase1": {"hold_s_mean": 1.28, "facts": {"process_start_time_seconds": START}}}))
    (r / "experiments/x2/g0m0/PHASE_PINS.json").write_text(json.dumps({"calA": {"files": {}}}))
    (r / ".gitignore").write_text("reports/x2/g0m0/\nreports/x2/g0m1/\n")
    A6.MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    A6.MANIFEST.write_text(json.dumps({"files": {f: A6.sha(r / f) for f in A6.FILES},
                                       "earlier_manifests_sha256": {f: A6.sha(r / f) for f in A6.EARLIER}}))
    subprocess.run(["git", "init", "-q", "-b", "main", str(r)], check=True)
    A6.git("add", "-A", check=True)
    A6.git("commit", "-qm", "base", check=True)
    return r


def _sealed(repo: Path, monkeypatch: pytest.MonkeyPatch, scope: list[str] | None = None, **kw) -> str:  # noqa: ANN003
    f = A6.draft(scope or ["g0m0"], expires_h=kw.get("expires_h", 48), stop_server_at_end=True,
                 revert_hygiene_at_end=False, identity=lambda: {"process_start_time_seconds": START, "models": [QWEN]})
    aid = f.stem
    A6.git("add", "-A", check=True)
    A6.git("commit", "-qm", "draft", check=True)
    monkeypatch.setenv("QUOTASHIFT_APPROVED", A6.SEAL_TOKEN.format(auth_id=aid))
    A6.seal(aid)
    monkeypatch.delenv("QUOTASHIFT_APPROVED")
    A6.git("add", "-A", check=True)
    A6.git("commit", "-qm", "seal", check=True)
    return aid


def test_sealed_authorization_verifies(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    aid = _sealed(repo, monkeypatch, ["g0m0", "g0m1"])
    assert A6.auth_problems(aid) == []
    a = A6.load(aid)
    assert a["platforms"]["g0m0"]["server_identity"]["process_start_time_seconds"] == START
    assert a["rules"]["stop_if_low_in"] == [5] and a["steps"][-1]["stop_server"] is True


def test_seal_needs_owner_token_and_committed_draft(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    f = A6.draft(["g0m0"], expires_h=48, stop_server_at_end=True, revert_hygiene_at_end=False,
                 identity=lambda: {"process_start_time_seconds": START, "models": [QWEN]})
    with pytest.raises(A6.Refused, match="commit the draft"):
        A6.seal(f.stem)
    A6.git("add", "-A", check=True)
    A6.git("commit", "-qm", "draft", check=True)
    with pytest.raises(A6.Refused, match="QUOTASHIFT_APPROVED"):
        A6.seal(f.stem)
    monkeypatch.setenv("QUOTASHIFT_APPROVED", "x2_a6_authorize_someone-else")
    with pytest.raises(A6.Refused):
        A6.seal(f.stem)
    assert A6.auth_problems(f.stem) == ["not sealed (owner approval missing)"]


def test_draft_refuses_wrong_server_and_dirty_tree(repo: Path) -> None:
    with pytest.raises(A6.Refused, match="process start time"):
        A6.draft(["g0m0"], expires_h=48, stop_server_at_end=True, revert_hygiene_at_end=False,
                 identity=lambda: {"process_start_time_seconds": START + 1, "models": [QWEN]})
    (repo / "stray.txt").write_text("x")
    with pytest.raises(A6.Refused, match="not clean"):
        A6.draft(["g0m0"], expires_h=48, stop_server_at_end=True, revert_hygiene_at_end=False)


def test_draft_refuses_resumed_stage_and_requalification(repo: Path) -> None:
    (repo / "reports/x2/g0m0/calA").mkdir(parents=True)
    (repo / "reports/x2/g0m0/calA/STAGE_LOG.json").write_text("{}")
    assert any("never resumes" in x for x in A6.entry_problems(["g0m0"]))
    (repo / "experiments/x2/g0m1").mkdir(parents=True)
    (repo / "experiments/x2/g0m1/QUALIFICATION.json").write_text("{}")
    assert any("g0m1: a qualification" in x for x in A6.entry_problems(["g0m0", "g0m1"]))


def _commit_all(msg: str = "x") -> None:
    A6.git("add", "-A", check=True)
    A6.git("commit", "-qm", msg, check=True)


@pytest.mark.parametrize("case", ["tamper_steps", "add_step", "frozen_input", "stray_commit", "a5_manifest",
                                  "earlier_manifest", "transport", "seal_edit"])
def test_mismatched_authorization_is_rejected(repo: Path, monkeypatch: pytest.MonkeyPatch, case: str) -> None:
    aid = _sealed(repo, monkeypatch)
    f = A6.auth_path(aid)
    a = json.loads(f.read_text())
    if case == "tamper_steps":
        a["steps"][0]["argv"] = ["scripts/x2_stage.py", "--rerun", "x"]
        f.write_text(json.dumps(a))
    elif case == "add_step":
        a["steps"].insert(1, {**a["steps"][2], "id": "g0m0.extra", "argv": ["/bin/sh", "-c", "true"]})
        f.write_text(json.dumps(a))
    elif case == "frozen_input":
        (repo / "experiments/x2/g0m0/QUALIFICATION.json").write_text('{"status": "pass"}')
    elif case == "stray_commit":
        (repo / "scripts/other.py").write_text("x")
    elif case == "a5_manifest":
        (repo / A6.FILES[1]).write_text("changed")
    elif case == "earlier_manifest":
        (repo / A6.EARLIER[0]).write_text("changed")
    elif case == "transport":
        a["transport"]["backend_url"] = "http://192.168.86.176:8000"
        f.write_text(json.dumps(a))
    elif case == "seal_edit":
        s = A6.seal_path(aid)
        s.write_text(s.read_text().replace(A6.SEAL_TOKEN.format(auth_id=aid), "x"))
    _commit_all(case)
    assert A6.auth_problems(aid), case


def test_expiry_and_revocation(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    aid = _sealed(repo, monkeypatch)
    exp = A6.datetime.fromisoformat(A6.load(aid)["expires_utc"])
    assert A6.auth_problems(aid, at=exp - timedelta(minutes=1)) == []
    assert any("expired" in x for x in A6.auth_problems(aid, at=exp))
    A6.STATE.mkdir(parents=True, exist_ok=True)
    for name in ("X2_A6_REVOKE", "X2_A5_REVOKE"):              # A6 honours both global revocation files
        (A6.STATE / name).write_text("stop")
        assert any("revoked" in x for x in A6.auth_problems(aid))
        (A6.STATE / name).unlink()
    assert A6.main(["revoke", "--auth", aid]) == 0
    assert any("revoked" in x for x in A6.auth_problems(aid))


def test_run_refuses_unsealed_and_is_one_time(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    f = A6.draft(["g0m0"], expires_h=48, stop_server_at_end=True, revert_hygiene_at_end=False,
                 identity=lambda: {"process_start_time_seconds": START, "models": [QWEN]})
    _commit_all()
    with pytest.raises(A6.Refused, match="not sealed"):
        A6.run(f.stem)
    aid = _sealed(repo, monkeypatch)
    assert A6.run(aid, gate_fn=lambda a, s: ["host hygiene not applied"]) == 4
    ev = [r["event"] for r in A6.read_audit(aid)]
    assert ev == ["run_started", "stopped"]
    assert (A6.audit_dir(aid) / "AUDIT.jsonl").read_bytes() == A6.live_audit(aid).read_bytes()
    assert not A6.git("status", "--porcelain").stdout.strip()            # everything committed
    with pytest.raises(A6.Refused, match="consumed"):
        A6.run(aid, gate_fn=lambda a, s: [])


def test_concurrent_campaign_lock(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    aid = _sealed(repo, monkeypatch)
    lock = A6.acquire_lock()
    with pytest.raises(A6.Refused, match="no concurrent"):
        A6.run(aid, gate_fn=lambda a, s: [])
    lock.unlink()


def _fake_steps(monkeypatch: pytest.MonkeyPatch, fail_at: str | None, post: dict | None = None) -> list[str]:
    ran: list[str] = []

    def child(argv, env, logf, *, revoke_check, timeout_s):  # noqa: ANN001, ANN202, ARG001
        sid = argv[argv.index("--step") + 1] if "--step" in argv else Path(argv[1]).name + ":" + " ".join(argv[2:])
        ran.append(sid)
        assert env[A6.A4.ENV] == "X2-A4" and env[A6.A4.SSH_ENV] == A6.SSH_DEST
        assert "QUOTASHIFT_IN_VPC_RUNNER" not in env
        return (1 if fail_at and fail_at in sid else 0), None
    monkeypatch.setattr(A6, "run_child", child)
    monkeypatch.setattr(A6, "internal_step", lambda auth, step, log: (ran.append(step["id"]) or 0, {}))
    monkeypatch.setattr(A6, "post_problems", lambda auth, step: (post or {}).get(step["id"], ([], {})))
    monkeypatch.setattr(A6, "resolve_argv", lambda step: [sys.executable, str(A6.REPO / step["argv"][0]),
                                                         *step["argv"][1:]])
    return ran


def test_failed_stage_stops_campaign_without_retry(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    aid = _sealed(repo, monkeypatch)
    ran = _fake_steps(monkeypatch, fail_at="g0m0.calA.stage")
    assert A6.run(aid, gate_fn=lambda a, s: []) == 4
    assert ran == ["g0m0.calA.stage"]
    st = A6.step_state(aid)
    assert set(st) == {"g0m0.calA.stage"} and "step_failed" in st["g0m0.calA.stage"]
    a = A6.load(aid)
    assert A6.gate(a, a["steps"][0], pins=lambda: [], host=lambda p, s: [], preflight=lambda p, e: []) != []


def test_low_rate_5_stops_before_main(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    aid = _sealed(repo, monkeypatch)
    (repo / "experiments/x2/g0m0/RATES.json").write_text(json.dumps({"low": 5, "low_feasible": True}))
    pp, info = A6.post_problems(A6.load(aid), next(s for s in A6.load(aid)["steps"] if s["id"] == "g0m0.rates"))
    assert info == {"low": 5, "low_feasible": True} and any("low = 5" in x for x in pp)
    (repo / "experiments/x2/g0m0/RATES.json").write_text(json.dumps({"low": 10, "low_feasible": False}))
    pp, _ = A6.post_problems(A6.load(aid), next(s for s in A6.load(aid)["steps"] if s["id"] == "g0m0.rates"))
    assert any("infeasible" in x for x in pp)
    (repo / "experiments/x2/g0m0/RATES.json").unlink()
    ran = _fake_steps(monkeypatch, None, post={"g0m0.rates": (["g0m0: low = 5 tok/s -> STOP (owner rule)"], {})})
    assert A6.run(aid, gate_fn=lambda a, s: []) == 4
    assert ran[-1].startswith("x2_select_rates.py") and not any("build_x2.py" in r for r in ran)


def test_full_flow_passes_in_order(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    aid = _sealed(repo, monkeypatch, ["g0m0", "g0m1"])
    ran = _fake_steps(monkeypatch, None)
    assert A6.run(aid, gate_fn=lambda a, s: []) == 0
    st = A6.step_state(aid)
    assert all("step_passed" in st[s["id"]] for s in A6.load(aid)["steps"])
    assert ran.index("g0m0.main.stage") < ran.index("g0m1.changeover") < ran.index("g0m1.qualify")
    assert "32/32 steps (100 %)" in A6.status(aid)


def test_exec_refuses_outside_the_consuming_run(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    aid = _sealed(repo, monkeypatch)
    assert A6.exec_step(aid, "g0m0.calA.stage", "nonce") == 3                    # never consumed
    ran = _fake_steps(monkeypatch, "g0m0.calA.stage")
    A6.run(aid, gate_fn=lambda a, s: [])
    nonce = json.loads((A6.audit_dir(aid) / "CONSUMED.json").read_text())["nonce"]
    monkeypatch.setenv("QUOTASHIFT_APPROVED", "x2_cal_g0m0")
    assert A6.exec_step(aid, "g0m0.calA.stage", nonce) == 3                      # already finished (failed)
    assert A6.exec_step(aid, "g0m0.rates", nonce) == 3                           # not a live step
    assert ran == ["g0m0.calA.stage"]


def test_exec_token_and_in_vpc_guard(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    aid = _sealed(repo, monkeypatch)
    d = A6.audit_dir(aid)
    d.mkdir(parents=True)
    (d / "CONSUMED.json").write_text(json.dumps({"nonce": "n"}))
    A6.audit(aid, "step_started", step="g0m0.calA.stage")
    _commit_all()
    called = []
    monkeypatch.setitem(A6.LIVE, "calA", lambda plat: called.append(plat) or 0)
    monkeypatch.setenv("QUOTASHIFT_APPROVED", "x2_main_g0m0")
    assert A6.exec_step(aid, "g0m0.calA.stage", "n") == 3
    monkeypatch.setenv("QUOTASHIFT_APPROVED", "x2_cal_g0m0")
    monkeypatch.setenv("QUOTASHIFT_IN_VPC_RUNNER", "1")
    assert A6.exec_step(aid, "g0m0.calA.stage", "n") == 3
    monkeypatch.delenv("QUOTASHIFT_IN_VPC_RUNNER")
    assert A6.exec_step(aid, "g0m0.calA.stage", "n") == 0 and called == ["g0m0"]


def test_gate_requires_previous_steps(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    aid = _sealed(repo, monkeypatch)
    a = A6.load(aid)
    ok = {"pins": lambda: [], "host": lambda p, s: [], "preflight": lambda p, e: []}
    monkeypatch.setattr(A6, "foreign_processes", lambda: [])
    assert A6.gate(a, a["steps"][0], **ok) == []
    assert any("previous step" in x for x in A6.gate(a, a["steps"][3], **ok))
    assert A6.gate(a, a["steps"][0], pins=lambda: ["pin_x2.py --check failed"], host=ok["host"],
                   preflight=ok["preflight"])
    monkeypatch.setattr(A6, "foreign_processes", lambda: ["123"])
    assert any("concurrent" in x for x in A6.gate(a, a["steps"][0], **ok))


def test_commit_refuses_writes_outside_authorized_paths(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    aid = _sealed(repo, monkeypatch)
    (repo / "experiments/x2/g0m0/RATES.json").write_text("{}")
    assert A6.commit(A6.load(aid), {"id": "t"}, "ok") == []
    (repo / "docs").mkdir(exist_ok=True)
    (repo / "docs/ELSEWHERE.md").write_text("x")
    assert any("outside" in x for x in A6.commit(A6.load(aid), {"id": "t"}, "no"))


def test_foreign_process_detection() -> None:
    ps = "\n".join([
        "1 0 /sbin/launchd",
        "10 1 caffeinate -i uv run python scripts/x2_a5.py run --auth a5-x",
        "11 10 uv run python scripts/x2_a5.py run --auth a5-x",
        "12 11 /repo/.venv/bin/python3 scripts/x2_a5.py run --auth a5-x",
        "20 1 /repo/.venv/bin/python3 scripts/x2_stage.py --platform g0m0 --phase calA --live",
        "21 1 /repo/.venv/bin/python3 -m quotashift.cli experiment x.yaml --reps 3 --live",
        "22 1 pgrep -fl scripts/x2_stage.py",
        "23 1 /repo/.venv/bin/python3 scripts/x2_a5.py status --auth a5-x",
        "25 1 /repo/.venv/bin/python3 scripts/x2_a5.py run --auth a5-y",
        "26 1 /repo/.venv/bin/python3 scripts/x2_a6.py status --auth a6-x",
        "24 1 zsh -c grep x2_qualify.py notes"])
    assert sorted(A6.foreign_processes(ps, me=12)) == ["20", "21", "25"]


def test_host_problems_parsing(monkeypatch: pytest.MonkeyPatch) -> None:
    good = ("applied this boot: " + " ".join(A6.HYGIENE_UNITS) + "\n#gpu\nVLLM::EngineCore\n#serve\n1\n#peers\n"
            + A6.RUNNER_WIRED + "\n")
    monkeypatch.setattr(A6, "server_identity", lambda: {"process_start_time_seconds": START, "models": [QWEN]})

    def with_out(out: str) -> list[str]:
        monkeypatch.setattr(A6, "ssh", lambda cmd, **k: SimpleNamespace(returncode=0, stdout=out))
        return A6.host_problems("g0m0", START)
    assert with_out(good) == []
    assert any("hygiene" in x for x in with_out(good.replace(" fstrim.timer", "")))
    assert any("GPU" in x for x in with_out(good.replace("VLLM::EngineCore", "VLLM::EngineCore\npython3")))
    assert any("foreign" in x for x in with_out(good + "10.10.10.99\n"))
    assert any("vllm serve" in x for x in with_out(good.replace("#serve\n1", "#serve\n2")))
    monkeypatch.setattr(A6, "ssh", lambda cmd, **k: SimpleNamespace(returncode=0, stdout=good))
    assert any("identity" in x for x in A6.host_problems("g0m0", START + 5))
    assert any("model" in x for x in A6.host_problems("g0m1", START))


def test_audit_log_carries_no_address(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    aid = _sealed(repo, monkeypatch)
    A6.audit(aid, "x", step=None, detail="peer 10.10.10.10 and http://10.10.10.2:8000")
    assert not A6.IPV4.search(A6.live_audit(aid).read_text())


def test_a2_validation_gate(repo: Path) -> None:
    f = repo / "reports/x2_a2/A2_VALIDATION_g0m0.json"
    f.parent.mkdir(parents=True)
    rec = {"summary": {"gate_orig": {"attack": [9, 10]}, "gate_a2": {"attack": [10, 10], "control": [10, 10]},
                       "victims_paired": [10, 10], "victims_paired_orig": [3, 10]},
           "frozen_offline_freeze": {"original_x2": {"passed": False}, "a2": {"passed": True}}}
    f.write_text(json.dumps(rec))
    assert A6.a2_validation_problems("g0m0") == []
    rec["summary"]["victims_paired"] = [9, 10]
    f.write_text(json.dumps(rec))
    assert A6.a2_validation_problems("g0m0")


# ------------------------------------------------------------------------------------------------ A6 changes
# The exact flags the g0m1 server carried when campaign a5-20261129-dfb9a977 stopped (preflight record
# reports/x2/readiness/2026-11-30T055744_host-preflight-gpu-node-2.json), and the shared template flags it recorded.
SHARED = ["--host", "<any>", "--port", "8000", "--dtype", "float16", "--max-model-len", "4096",
          "--gpu-memory-utilization", "0.80", "--enable-prefix-caching", "--enable-prompt-tokens-details",
          "--max-num-seqs", "256", "--max-num-batched-tokens", "2048"]
MISTRAL = ["--tokenizer-mode", "mistral", "--config-format", "mistral", "--load-format", "mistral"]


def test_template_extra_from_the_frozen_start_script() -> None:
    assert A6.template_extra("g0m0") == []
    assert A6.template_extra("g0m1") == MISTRAL
    with pytest.raises(ValueError):
        A6.template_extra("g1m0")


def test_changeover_flags_check_accepts_the_real_g0m1_server() -> None:
    rec = json.loads((REPO / "reports/x2/readiness/2026-11-30T055744_host-preflight-gpu-node-2.json").read_text())
    rs = rec["running_server"]
    assert rs["flags_equal_g0_template"] is False                  # what stopped A5
    assert rs["template_flags"] == SHARED and rs["flags"] == SHARED + MISTRAL
    assert A6.flags_match_template(rs, "g0m1") is True              # A6
    assert A6.flags_match_template({"template_flags": SHARED, "flags": SHARED}, "g0m0") is True
    for bad in (SHARED, SHARED + MISTRAL[:4], SHARED + MISTRAL + ["--enforce-eager"], MISTRAL + SHARED,
                [x.replace("0.80", "0.90") for x in SHARED] + MISTRAL):
        assert A6.flags_match_template({"template_flags": SHARED, "flags": bad}, "g0m1") is False, bad
    assert A6.flags_match_template({"template_flags": SHARED, "flags": SHARED + MISTRAL}, "g0m0") is False
    assert A6.flags_match_template({"template_flags": [], "flags": []}, "g0m0") is False


def test_changeover_step_end_to_end(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """internal_step('changeover') with ssh, the preflight and the identity faked: g0m1 passes with the Mistral flags
    and fails with any other flag set (A5 failed it with the correct ones)."""
    import build_x2
    spec = build_x2.PLATFORMS["g0m1"]
    calls: list[str] = []
    monkeypatch.setattr(A6, "ssh", lambda cmd, **k: calls.append(cmd) or SimpleNamespace(returncode=0, stdout="ok"))
    monkeypatch.setattr(A6, "server_identity", lambda: {"process_start_time_seconds": 7.0, "models": [spec["model"]]})
    monkeypatch.setattr(A6, "host_problems", lambda plat, st: [] if st == 7.0 else ["identity"])
    monkeypatch.setattr(A6, "audit_dir", lambda aid: tmp_path / "audit")
    readiness = tmp_path / "reports/x2/readiness"
    readiness.mkdir(parents=True)
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts/x1_g0_server.sh").write_bytes((REPO / "scripts/x1_g0_server.sh").read_bytes())
    monkeypatch.setattr(A6, "REPO", tmp_path)

    def outcome(flags: list[str]) -> tuple[int, dict]:
        for f in readiness.glob("*"):
            f.unlink()
        (readiness / "2026-11-30T000000_host-preflight-gpu-node-2.json").write_text(json.dumps({"running_server": {
            "model": spec["model"], "revision": spec["revision"], "flags": flags, "template_flags": SHARED,
            "flags_equal_g0_template": flags == SHARED, "env_equal_template": True}}))
        monkeypatch.setattr(A6.subprocess, "run", lambda *a, **k: SimpleNamespace(returncode=0, stdout="pre"))
        step = {"id": "g0m1.changeover", "platform": "g0m1", "kind": "changeover"}
        return A6.internal_step({"auth_id": "a6-20261130-00000000"}, step, lambda m: None)
    rc, info = outcome(SHARED + MISTRAL)
    assert rc == 0 and info["template_match"] is True and info["server_identity"]["process_start_time_seconds"] == 7.0
    assert calls == ["bash -s -- stop", "bash -s -- start g0m1"]
    assert outcome(SHARED)[0] == 1                                          # Mistral flags missing
    assert outcome(SHARED + MISTRAL + ["--enforce-eager"])[0] == 1           # anything extra


def _complete_g0m0(repo: Path, *, ok: bool = True) -> None:
    for d in ("calA", "main"):
        (repo / f"reports/x2/g0m0/{d}").mkdir(parents=True, exist_ok=True)
        (repo / f"reports/x2/g0m0/{d}/STAGE_LOG.json").write_text(json.dumps(
            {"status": "completed", "blocks": {"b1": {"status": "passed"}, "b2": {"status": "passed" if ok else
                                                                                   "failed"}}}))
    (repo / "experiments/x2/g0m0/RATES.json").write_text(json.dumps({"low": 205, "low_feasible": True}))


def test_g0m1_alone_needs_g0m0_complete(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    assert any("g0m0 is not complete" in x for x in A6.entry_problems(["g0m1"]))
    _complete_g0m0(repo, ok=False)
    assert any("g0m0 is not complete" in x for x in A6.entry_problems(["g0m1"]))
    _complete_g0m0(repo)
    assert A6.entry_problems(["g0m1"]) == []
    _commit_all("g0m0 done")
    aid = _sealed(repo, monkeypatch, ["g0m1"])
    a = A6.load(aid)
    assert A6.auth_problems(aid) == []
    assert a["platforms"]["g0m1"]["server_identity"].startswith("recorded by step g0m1.changeover")
    assert "g0m0" not in a["platforms"]
    assert set(A6.G0M0_DONE) <= set(a["frozen_inputs_sha256"])          # git-ignored stage logs included by hash
    assert a["steps"][0]["id"] == "g0m1.changeover" and a["steps"][-1]["stop_server"] is True


def test_g0m1_alone_frozen_g0m0_records(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _complete_g0m0(repo)
    _commit_all("g0m0 done")
    aid = _sealed(repo, monkeypatch, ["g0m1"])
    (repo / "reports/x2/g0m0/main/STAGE_LOG.json").write_text('{"status": "edited"}')    # git-ignored, still caught
    assert any("frozen input reports/x2/g0m0/main/STAGE_LOG.json" in x for x in A6.auth_problems(aid))


def test_g0m1_alone_full_flow(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _complete_g0m0(repo)
    _commit_all("g0m0 done")
    aid = _sealed(repo, monkeypatch, ["g0m1"])
    ran = _fake_steps(monkeypatch, None)
    assert A6.run(aid, gate_fn=lambda a, s: []) == 0
    assert ran[0] == "g0m1.changeover" and ran[-1] == "campaign.close"
    assert ran.index("g0m1.qualify") < ran.index("g0m1.calA.stage") < ran.index("g0m1.main.stage")
    assert "20/20 steps (100 %)" in A6.status(aid)
    assert all(m.startswith(("X2-A6 " + aid, "seal", "draft", "base", "g0m0")) for m in
               A6.git("log", "--format=%s").stdout.splitlines())


def test_a5_lock_blocks_a6(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    aid = _sealed(repo, monkeypatch)
    A6.STATE.mkdir(parents=True, exist_ok=True)
    (A6.STATE / "x2_a5.lock").write_text("1")
    with pytest.raises(A6.Refused, match="A5 campaign"):
        A6.run(aid, gate_fn=lambda a, s: [])
    assert not A6.audit_dir(aid).exists()


def test_a6_does_not_touch_a5_artifacts() -> None:
    """A5 is frozen: its manifest still verifies and A6 lists it as an earlier manifest."""
    import pin_x2_a5
    assert pin_x2_a5.check() == []
    assert "experiments/x2_a5/AMENDMENT_A5_SHA256.json" in A6.EARLIER
    import inspect
    assert '"pin_x2_a5.py", "pin_x2_a6.py"' in inspect.getsource(A6.pins_problems)
    assert A6.AMENDMENT == "X2-A6" and A6.SEAL_TOKEN.startswith("x2_a6_") and A6.AUTH_DIR.parts[-2] == "x2_a6"
