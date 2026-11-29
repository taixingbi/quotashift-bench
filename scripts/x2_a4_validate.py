"""X2 Amendment A4 (DRAFT) offline validation, runner preflight and post-run transport audit.

    uv run python scripts/x2_a4_validate.py --out reports/x2_a4/A4_OFFLINE_VALIDATION.json   # offline matrix
    uv run python scripts/x2_a4_validate.py --preflight --platform g0m0      # runner-side, NO network traffic
    uv run python scripts/x2_a4_validate.py --audit-results results/x2_g0m0_*  # every run manifest used the wired URL

Offline matrix (no network: every HTTP call is intercepted at httpx.HTTPTransport and answered by a stub that records
the URL; the A4 manifest is a temporary in-memory candidate, never the real freeze):
  pins        v5, X2 Freeze 1, A2, A3, X1 (+A1) verify; A4 scope hashes equal the X2 Freeze 1 target pins
  fail_closed fresh subprocesses (the `quotashift experiment` block path inherits the same env): G0 target with the
              variable unset / wrong / set-without-A4-freeze is refused; the pinned CLI refuses too
  overlay     effective G0 profile = frozen YAML with exactly backend_url replaced
  invariance  every other target file loads identically with the variable unset and set
  paths       each X2 execution path, called with the loaded G0 target, contacts only 10.10.10.2:8000
  counters    Qwen keeps the frozen 16-worker counter; Mistral under A3 gets the sequential counter; both on the wired URL
  ssh         QUOTASHIFT_X2_SSH_HOST must resolve to 10.10.10.2 (ssh -G, local config only)
  ordering    a forgotten override, after a passed approval + TTY "yes", raises before ANY request and before any
              record is written (qualification is not consumed); missing approval tokens still refuse first
  audit       the post-run audit accepts wired manifests and rejects Wi-Fi ones
"""

from __future__ import annotations

import argparse
import builtins
import contextlib
import json
import os
import subprocess
import sys
import tempfile
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import httpx
import yaml

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))

from quotashift import targets as T  # noqa: E402
from quotashift.x2 import transport_a4 as A4  # noqa: E402

QWEN, MISTRAL = "x2-g0-qwen", "x2-g0-mistral"
PLAT_TARGET = {"g0m0": QWEN, "g0m1": MISTRAL}
WIRED_NETLOC = urlsplit(A4.WIRED_URL).netloc


# ---------------------------------------------------------------- helpers
class Recorder:
    """Stub transport: records every sync httpx request, answers with a minimal plausible vLLM response."""

    def __init__(self) -> None:
        self.urls: list[str] = []

    def __call__(self, _self: Any, request: httpx.Request) -> httpx.Response:
        self.urls.append(str(request.url))
        path = request.url.path
        if path == "/version":
            return httpx.Response(200, json={"version": "0.17.1"})
        if path == "/metrics":
            return httpx.Response(200, text="process_start_time_seconds 1.0\nvllm:prefix_cache_hits_total 0\n")
        if path == "/v1/models":
            return httpx.Response(200, json={"data": []})
        if path == "/tokenize":
            body = json.loads(request.content or b"{}")
            ids = [1] + list(range(100, 100 + len(str(body.get("prompt", "")).split())))
            return httpx.Response(200, json={"count": len(ids), "tokens": ids, "max_model_len": 4096})
        if path == "/v1/completions":
            return httpx.Response(200, text='data: {"choices":[{"text":"x"}]}\n\ndata: [DONE]\n\n',
                                  headers={"content-type": "text/event-stream"})
        return httpx.Response(200, json={})

    def netlocs(self) -> list[str]:
        return sorted({urlsplit(u).netloc for u in self.urls})


@contextlib.contextmanager
def intercepted() -> Iterator[Recorder]:
    rec = Recorder()
    orig = httpx.HTTPTransport.handle_request
    httpx.HTTPTransport.handle_request = lambda s, r: rec(s, r)  # type: ignore[method-assign]
    try:
        yield rec
    finally:
        httpx.HTTPTransport.handle_request = orig  # type: ignore[method-assign]


@contextlib.contextmanager
def env(**kv: str | None) -> Iterator[None]:
    old = {k: os.environ.get(k) for k in kv}
    for k, v in kv.items():
        if v is None:
            os.environ.pop(k, None)
        else:
            os.environ[k] = v
    try:
        yield
    finally:
        for k, v in old.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


@contextlib.contextmanager
def candidate_freeze() -> Iterator[Path]:
    """A temporary, in-process-only A4 manifest (the real freeze is never written by validation)."""
    import pin_x2_a4

    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "AMENDMENT_A4_SHA256.json"
        p.write_text(json.dumps(pin_x2_a4.manifest("A4 VALIDATION (temporary, not a freeze)")))
        old = A4.MANIFEST
        A4.MANIFEST = p
        try:
            yield p
        finally:
            A4.MANIFEST = old


def frozen_yaml(name: str) -> dict:
    return yaml.safe_load((T.TARGETS_DIR / f"{name}.yaml").read_text())


def sub_load(name: str, transport: str | None) -> tuple[int, str]:
    e = {k: v for k, v in os.environ.items() if k not in (A4.ENV, A4.SSH_ENV)}
    if transport is not None:
        e[A4.ENV] = transport
    code = (f"from quotashift.targets import load_target\n"
            f"try:\n print('URL', load_target({name!r}).backend_url)\n"
            f"except Exception as x:\n print('REFUSED', type(x).__name__, x); raise SystemExit(7)\n")
    r = subprocess.run([sys.executable, "-c", code], cwd=REPO, env=e, capture_output=True, text=True, timeout=120)
    return r.returncode, (r.stdout + r.stderr).strip()[-400:]


def row(rows: list[dict], section: str, check: str, ok: bool, detail: Any = None) -> None:
    rows.append({"section": section, "check": check, "ok": bool(ok), "detail": detail})


# ---------------------------------------------------------------- matrix sections
def sec_pins(rows: list[dict]) -> None:
    for s in ("pin_v5", "pin_x2", "pin_x2_a2", "pin_x2_a3", "pin_x1"):
        r = subprocess.run([sys.executable, str(REPO / "scripts" / f"{s}.py"), "--check"], cwd=REPO,
                           capture_output=True, text=True)
        row(rows, "pins", f"{s} --check", r.returncode == 0, r.stdout.strip().splitlines()[-1:] or r.stderr[-200:])
    import pin_x2_a4

    row(rows, "pins", "A4 earlier chain + scope hashes == X2 Freeze 1 target pins", not pin_x2_a4.earlier_problems(),
        pin_x2_a4.earlier_problems())
    for n, h in A4.SCOPE.items():
        row(rows, "pins", f"{n}.yaml bytes == X2 Freeze 1 pin (unedited)", A4._sha(T.TARGETS_DIR / f"{n}.yaml") == h)
    row(rows, "pins", "A4 freeze status (informational; validation uses a temporary manifest only)", True,
        "real freeze present" if A4.MANIFEST.exists() else "absent: A4 is a draft")


def sec_fail_closed(rows: list[dict]) -> None:
    frozen = not A4.freeze_problems()
    for n in (QWEN, MISTRAL):
        rc, out = sub_load(n, None)
        row(rows, "fail_closed", f"{n}: variable unset -> refused", rc == 7 and "TransportRefused" in out, out)
        rc, out = sub_load(n, "X2-A3")
        row(rows, "fail_closed", f"{n}: wrong value -> refused", rc == 7 and "not a known transport" in out, out)
        rc, out = sub_load(n, A4.AMENDMENT)
        if frozen:
            row(rows, "fail_closed", f"{n}: X2-A4 + frozen A4 -> wired URL", rc == 0 and A4.WIRED_URL in out, out)
        else:
            row(rows, "fail_closed", f"{n}: X2-A4 without the A4 freeze -> refused (hook runs in subprocesses)",
                rc == 7 and "freeze has not been made" in out, out)
    e = {k: v for k, v in os.environ.items() if k not in (A4.ENV, A4.SSH_ENV)}
    r = subprocess.run([sys.executable, "-m", "quotashift.cli", "target", "show", QWEN], cwd=REPO, env=e,
                       capture_output=True, text=True, timeout=120)
    out = (r.stdout + r.stderr)
    row(rows, "fail_closed", "pinned CLI (block-subprocess entry) refuses G0 target without A4 (exit 2)",
        r.returncode == 2 and f"Set {A4.ENV}={A4.AMENDMENT}" in out and A4.FROZEN_URL not in r.stdout,
        {"rc": r.returncode, "out": out.strip()[-300:]})
    rc, out = sub_load("x2-g1-qwen", "typo")
    row(rows, "fail_closed", "a typo in the variable is refused for every target", rc == 7, out)


def sec_overlay_and_invariance(rows: list[dict]) -> None:
    with candidate_freeze(), env(**{A4.ENV: A4.AMENDMENT, A4.SSH_ENV: None}):
        for n in (QWEN, MISTRAL):
            eff = T.load_target(n).model_dump()
            raw = T.TargetProfile(**frozen_yaml(n)).model_dump()
            diff = sorted(k for k in raw if raw[k] != eff[k])
            row(rows, "overlay", f"{n}: only backend_url differs, now {A4.WIRED_URL}",
                diff == ["backend_url"] and eff["backend_url"] == A4.WIRED_URL,
                {"diff": diff, "model": eff["model"], "model_revision": eff["model_revision"],
                 "max_model_len": eff["max_model_len"], "gpu_telemetry": eff["gpu_telemetry"]})
        with env(QUOTASHIFT_TARGET=QWEN):
            row(rows, "overlay", "active_target() via QUOTASHIFT_TARGET resolves the overlay",
                T.active_target().backend_url == A4.WIRED_URL)
    others = [n for n in T.list_targets() if n not in A4.SCOPE]
    bad = []
    for n in others:
        raw = T.TargetProfile(**frozen_yaml(n))
        for v in (None, A4.AMENDMENT):
            with env(**{A4.ENV: v}):
                if T.load_target(n) != raw:
                    bad.append(f"{n} ({v})")
    row(rows, "invariance", f"{len(others)} other targets load identically (unset and X2-A4)", not bad, bad or others)


def sec_paths(rows: list[dict]) -> None:
    import x2_qualify as xq

    from quotashift.instrumentation.cache_reset import reset_and_verify
    from quotashift.local import backend_for, current_server_start
    from quotashift.workload import tokenize as TK
    from quotashift.workload import tokenize_a3
    from quotashift.x2.arrivals_a2 import load_scenario_any

    sc_path = next(iter(sorted((REPO / "experiments" / "x2" / "g1m0" / "calA").glob("x2_*.yaml"))))
    sc = load_scenario_any(sc_path)
    with candidate_freeze(), env(**{A4.ENV: A4.AMENDMENT, A4.SSH_ENV: None}):
        for n in (QWEN, MISTRAL):
            t = T.load_target(n)
            calls: dict[str, Any] = {
                "qualification Live.ttft (x2_qualify.py:291)": lambda t=t: xq.Live(t.backend_url, t.model).ttft("a b"),
                "health / target check (check_target)": lambda t=t: T.check_target(t),
                "trace-freeze server identity (current_server_identity)": lambda t=t: T.current_server_identity(t),
                "stage server_start_fn /metrics (current_server_start)": lambda t=t: current_server_start(t),
                "block pre-reset (reset_and_verify)": lambda t=t: reset_and_verify(t.backend_url, t.model, tag="a4"),
                "trace-freeze + runtime counter (frozen VllmTokenizer)": lambda t=t: TK.VllmTokenizer(
                    t.backend_url, t.model)(["a b c"]),
            }
            if n == MISTRAL:
                calls["Mistral A3 sequential counter (a3_counter)"] = lambda t=t: tokenize_a3.a3_counter(
                    t.backend_url, t.model)(["a b c"])
            for label, fn in calls.items():
                with intercepted() as rec:
                    with contextlib.suppress(Exception):
                        fn()
                row(rows, "paths", f"{n}: {label}", bool(rec.urls) and rec.netlocs() == [WIRED_NETLOC],
                    {"requests": len(rec.urls), "hosts": rec.netlocs()})
            b = backend_for(sc, t)
            row(rows, "paths", f"{n}: runtime BackendConfig.base_url (local.backend_for; recorded in manifests)",
                b.base_url.rstrip("/") == A4.WIRED_URL, b.base_url)
    static = []
    for rel in ("scripts/x2_qualify.py", "scripts/x2_stage.py", "scripts/x2_a2_stage.py", "scripts/x2_a3.py",
                "scripts/freeze_x2_traces.py", "scripts/freeze_x2_a2_traces.py", "scripts/v5_stage.py",
                "src/quotashift/local.py", "src/quotashift/cli.py", "src/quotashift/x2/qualification.py",
                "src/quotashift/workload/tokenize.py", "src/quotashift/workload/tokenize_a3.py"):
        txt = (REPO / rel).read_text()
        if "192.168." in txt or "configs/targets/x2-g0" in txt:
            static.append(rel)
    row(rows, "paths", "no X2 execution file hardcodes an address or reads a G0 YAML directly", not static, static)


def sec_counters(rows: list[dict]) -> None:
    from quotashift.workload import tokenize as TK
    from quotashift.workload import tokenize_a3

    with candidate_freeze(), env(**{A4.ENV: A4.AMENDMENT, A4.SSH_ENV: None}):
        q, m = T.load_target(QWEN), T.load_target(MISTRAL)
        frozen_cls = TK.VllmTokenizer
        c = TK.VllmTokenizer(q.backend_url, q.model)
        row(rows, "counters", "Qwen: frozen VllmTokenizer, 16 workers, wired identity",
            type(c).__name__ == "VllmTokenizer" and c._workers == 16 and c.identity["base_url"] == A4.WIRED_URL,
            c.identity)
        try:
            tokenize_a3.install()
            cq = TK.VllmTokenizer(q.backend_url, q.model)
            cm = TK.VllmTokenizer(m.backend_url, m.model)
            row(rows, "counters", "under A3: Qwen still the frozen class (bit-for-bit)", type(cq) is frozen_cls,
                type(cq).__name__)
            row(rows, "counters", "under A3: Mistral sequential, 1 worker, A3 identity on the wired URL",
                type(cm).__name__ == "SequentialMistralTokenizer" and cm.identity.get("amendment") == "X2-A3"
                and cm.identity["base_url"] == A4.WIRED_URL, cm.identity)
        finally:
            tokenize_a3.uninstall()
        row(rows, "counters", "A4 does not touch the counter binding", TK.VllmTokenizer is frozen_cls)


def sec_ssh(rows: list[dict]) -> None:
    orig = A4.ssh_hostname
    try:
        for label, got, want_ok in (("wired", A4.WIRED_HOST, True), ("Wi-Fi", "192.168.86.176", False),
                                    ("unresolvable", None, False)):
            A4.ssh_hostname = lambda _a, g=got: g  # type: ignore[assignment]
            with env(**{A4.SSH_ENV: "alias"}):
                row(rows, "ssh", f"QUOTASHIFT_X2_SSH_HOST -> {label}: {'accepted' if want_ok else 'refused'}",
                    (not A4.ssh_problems()) == want_ok, A4.ssh_problems())
    finally:
        A4.ssh_hostname = orig  # type: ignore[assignment]
    row(rows, "ssh", "environment: alias gpu-node-2 resolves to the wired address",
        A4.ssh_hostname("gpu-node-2") == A4.WIRED_HOST,
        "wired" if A4.ssh_hostname("gpu-node-2") == A4.WIRED_HOST else "NOT wired (use the wired address/alias)")
    row(rows, "ssh", "environment: explicit wired destination resolves to 10.10.10.2",
        A4.ssh_hostname(f"x@{A4.WIRED_HOST}") == A4.WIRED_HOST)


def sec_ordering(rows: list[dict]) -> None:
    import x2_a2_stage as xa2
    import x2_qualify as xq
    import x2_stage as xs

    class _Tty:
        def isatty(self) -> bool:
            return True

    with tempfile.TemporaryDirectory() as d:
        cases = {
            "x2_qualify --live g0m0": (xq, ["x2_qualify.py", "--platform", "g0m0", "--live"]),
            "x2_stage --live g0m0 calA": (xs, ["x2_stage.py", "--platform", "g0m0", "--phase", "calA", "--live",
                                               "--out-root", d]),
            "x2_a2_stage --live g0m1 main": (xa2, ["x2_a2_stage.py", "--platform", "g0m1", "--live",
                                                   "--out-root", d]),
        }
        for label, (mod, argv) in cases.items():
            q = REPO / "experiments" / "x2" / argv[2] / "QUALIFICATION.json"
            before = q.exists()
            orig_lp, orig_in, orig_stdin, orig_argv = mod.live_problems, builtins.input, sys.stdin, sys.argv
            mod.live_problems = lambda *a, **k: []
            builtins.input = lambda *_a: "yes"
            sys.stdin = _Tty()  # type: ignore[assignment]
            sys.argv = argv
            outcome = "no exception"
            try:
                tgt = PLAT_TARGET[argv[2]]
                with env(**{A4.ENV: None, A4.SSH_ENV: None, "QUOTASHIFT_TARGET": tgt,
                            "QUOTASHIFT_APPROVED": None}), intercepted() as rec:
                    try:
                        mod.main()
                    except A4.TransportRefused as e:
                        outcome = f"TransportRefused: {str(e)[:120]}"
            finally:
                mod.live_problems, builtins.input, sys.stdin, sys.argv = orig_lp, orig_in, orig_stdin, orig_argv
            row(rows, "ordering", f"{label}: approval+yes passed, override forgotten -> refused before any request",
                outcome.startswith("TransportRefused") and not rec.urls and q.exists() == before,
                {"outcome": outcome, "requests": len(rec.urls), "qualification_record_created": q.exists() and not before})
    e = {k: v for k, v in os.environ.items() if k not in ("QUOTASHIFT_APPROVED",)}
    e.update({A4.ENV: A4.AMENDMENT, "QUOTASHIFT_TARGET": QWEN})
    for label, cmd in (("x2_qualify --live (no token, no TTY)", ["scripts/x2_qualify.py", "--platform", "g0m0", "--live"]),
                       ("x2_stage --live calA (no token, no TTY)",
                        ["scripts/x2_stage.py", "--platform", "g0m0", "--phase", "calA", "--live"]),
                       ("x2_a3 stage --live calA g0m1 (no token, no TTY)",
                        ["scripts/x2_a3.py", "stage", "--platform", "g0m1", "--phase", "calA", "--live"])):
        r = subprocess.run([sys.executable, *cmd], cwd=REPO, env=e, stdin=subprocess.DEVNULL, capture_output=True,
                           text=True, timeout=300)
        out = r.stdout + r.stderr
        row(rows, "ordering", f"{label}: frozen approval gate still refuses first", r.returncode == 3 and "REFUSED" in out,
            out.strip().splitlines()[:4])


def audit(paths: list[Path]) -> list[str]:
    """Every G0 run manifest under `paths` must have used the wired URL (backend_info + backend_identity)."""
    bad, n = [], 0
    for root in paths:
        if not root.exists():
            continue
        for man in sorted(root.rglob("manifest.json")) if root.is_dir() else [root]:
            m = json.loads(man.read_text())
            urls = {(m.get("backend_info") or {}).get("base_url"),
                    ((m.get("run_context") or {}).get("backend_identity") or {}).get("base_url")} - {None}
            if not urls:
                continue
            n += 1
            if {u.rstrip("/") for u in urls} != {A4.WIRED_URL}:
                bad.append(f"{man}: non-wired base_url")
    return bad if n else ["no run manifests with a base_url found"]


def sec_audit(rows: list[dict]) -> None:
    with tempfile.TemporaryDirectory() as d:
        good, wifi = Path(d) / "good", Path(d) / "wifi"
        for p, u in ((good, A4.WIRED_URL), (wifi, A4.FROZEN_URL)):
            p.mkdir()
            (p / "manifest.json").write_text(json.dumps({"backend_info": {"base_url": u},
                                                         "run_context": {"backend_identity": {"base_url": u}}}))
        row(rows, "audit", "wired manifests accepted", not audit([good]))
        row(rows, "audit", "Wi-Fi manifest rejected", bool(audit([wifi])))


# ---------------------------------------------------------------- preflight (runner-side, no traffic)
def preflight(plat: str) -> dict:
    import pin_x2_a4

    p: dict[str, Any] = {"platform": plat, "target": PLAT_TARGET[plat], "utc": datetime.now(UTC).isoformat()}
    p["a4_check"] = pin_x2_a4.check()
    p["env"] = {A4.ENV: os.environ.get(A4.ENV), "QUOTASHIFT_TARGET": os.environ.get("QUOTASHIFT_TARGET"),
                A4.SSH_ENV: "set" if os.environ.get(A4.SSH_ENV) else None}
    p["ssh_problems"] = A4.ssh_problems() if os.environ.get(A4.SSH_ENV) else [f"{A4.SSH_ENV} not set"]
    r = subprocess.run(["route", "-n", "get", A4.WIRED_HOST], capture_output=True, text=True)
    dev = next((ln.split(":", 1)[1].strip() for ln in r.stdout.splitlines() if ln.strip().startswith("interface:")), None)
    hw = None
    if dev and sys.platform == "darwin":
        lines = subprocess.run(["networksetup", "-listallhardwareports"], capture_output=True, text=True).stdout.splitlines()
        for i, ln in enumerate(lines):
            if ln.strip() == f"Device: {dev}" and i > 0:
                hw = lines[i - 1].split(":", 1)[1].strip()
    p["runner_route"] = {"device": dev, "hardware_port": hw, "wired": hw is not None and "Wi-Fi" not in hw}
    problems = list(p["a4_check"]) + list(p["ssh_problems"])
    if os.environ.get(A4.ENV) != A4.AMENDMENT:
        problems.append(f"{A4.ENV} must be {A4.AMENDMENT}")
    if os.environ.get("QUOTASHIFT_TARGET") != PLAT_TARGET[plat]:
        problems.append(f"QUOTASHIFT_TARGET must be {PLAT_TARGET[plat]}")
    if not p["runner_route"]["wired"]:
        problems.append("runner route to 10.10.10.2 is not a wired interface")
    if not problems:
        try:
            p["effective_backend_url"] = T.load_target(PLAT_TARGET[plat]).backend_url
        except A4.TransportRefused as e:
            problems.append(str(e))
    p["problems"], p["ready"] = problems, not problems
    return p


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out")
    ap.add_argument("--preflight", action="store_true")
    ap.add_argument("--platform", choices=tuple(PLAT_TARGET))
    ap.add_argument("--audit-results", nargs="+", type=Path)
    a = ap.parse_args()
    if a.audit_results:
        bad = audit(a.audit_results)
        print("A4 transport audit: all run manifests used " + A4.WIRED_URL if not bad else "AUDIT FAIL:\n  " +
              "\n  ".join(bad[:50]))
        return 0 if not bad else 1
    if a.preflight:
        if not a.platform:
            ap.error("--preflight needs --platform")
        rec = preflight(a.platform)
        print(json.dumps(rec, indent=1))
        return 0 if rec["ready"] else 3
    rows: list[dict] = []
    for sec in (sec_pins, sec_fail_closed, sec_overlay_and_invariance, sec_paths, sec_counters, sec_ssh,
                sec_ordering, sec_audit):
        sec(rows)
    env_rows = {"ssh: environment: alias gpu-node-2 resolves to the wired address"}   # owner action, informational
    hard = [r for r in rows if not r["ok"] and f"{r['section']}: {r['check']}" not in env_rows]
    rec = {"label": "X2 Amendment A4 offline validation (DRAFT; temporary manifest; no network)",
           "created_utc": datetime.now(UTC).isoformat(), "n_checks": len(rows),
           "n_pass": sum(r["ok"] for r in rows), "hard_failures": len(hard), "rows": rows}
    for r in rows:
        print(f"{'PASS' if r['ok'] else 'FAIL'}  [{r['section']}] {r['check']}")
    print(f"{rec['n_pass']}/{rec['n_checks']} pass; hard failures: {rec['hard_failures']}")
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(json.dumps(rec, indent=1, default=str) + "\n")
    return 0 if not hard else 1


if __name__ == "__main__":
    raise SystemExit(main())
