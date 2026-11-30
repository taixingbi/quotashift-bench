"""X2 final evidence audit, four platforms (owner "Final Analysis Authorization", 2026-11-30). Read-only, outcome-blind.

    uv run python scripts/x2_final_audit.py            # -> reports/x2/final/FINAL_EVIDENCE_AUDIT.{json,md}

Checks, per platform (g0m0, g0m1, g1m0, g1m1): qualification; calibration A and main stage logs (status, blocks,
gates, cache resets, reruns, server identity); rates; the four main cells (synthetic flag, every validity gate, the
14 v5 gate names, protocol version, scenario id, model / revision / vLLM, server start, seed sets, attack/control
pairing, run directories, boundary snapshots, missing values in the primary-analysis input columns); the A2 / A3 / A4
amendment evidence; every SHA-256 checksum list; and the A5 / A6 authorization provenance.

Outcome-blind by construction: it never reads a TTFT, ratio, SLO or any other outcome VALUE. From summary.csv it reads
only `run_dir`, `arm`, `seed`, `synthetic_backend` and the null-ness (not the values) of the columns the frozen
analysis consumes; from manifest.json it reads only validity, provenance, identity and seed keys (never `analysis`,
`per_seed` or `secondary`). The rate rule's `low` / `low_feasible` (a pre-registered calibration gate) is reported.
It repairs nothing and reruns nothing.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
import build_x2  # noqa: E402  (frozen)
import v5_analysis as va  # noqa: E402  (frozen; read-only import)
import x2_analysis as xa  # noqa: E402  (frozen; read-only import)

OUT = REPO / "reports" / "x2" / "final"
PLATFORMS = ("g0m0", "g0m1", "g1m0", "g1m1")
ANALYSIS_INPUTS = ("victim_user_ttft_mean_ms", "victim_backend_ttft_mean_ms", "victim_gateway_queue_mean_ms",
                   "victim_slo_success_offered", "competitor_requests", "competitor_offered", "victim_censored_fraction")
AUTHS = (("X2-A5", "x2_a5", "a5-20261129-fb90c407"), ("X2-A5", "x2_a5", "a5-20261129-dfb9a977"),
         ("X2-A6", "x2_a6", "a6-20261130-3ab624a5"))
PINS = ("pin_v5.py", "pin_x2.py", "pin_x2_a3.py", "pin_x2_a4.py", "pin_x2_a5.py", "pin_x2_a6.py")
HEX64 = re.compile(r"^[0-9a-f]{64}$")


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def rel(p: Path) -> str:
    try:
        return str(p.resolve().relative_to(REPO))
    except ValueError:
        return str(p)


def sh(*argv: str, timeout: int = 900) -> tuple[int, str]:
    r = subprocess.run([sys.executable, *argv], cwd=REPO, capture_output=True, text=True, timeout=timeout)
    return r.returncode, (r.stdout + r.stderr).strip()


def jload(p: Path) -> dict:
    return json.loads(p.read_text())


# ------------------------------------------------------------------------------------------------ pins
def pins() -> dict:
    out = {}
    for s in PINS:
        rc, txt = sh(f"scripts/{s}", "--check")
        out[s] = {"ok": rc == 0, "last": txt.splitlines()[-1] if txt else ""}
    return out


# ------------------------------------------------------------------------------------------------ stages
def stage(plat: str, phase: str, n_blocks: int) -> dict:
    f = REPO / "reports" / "x2" / plat / phase / "STAGE_LOG.json"
    if not f.exists():
        return {"ok": False, "problems": ["STAGE_LOG.json missing"]}
    s = jload(f)
    bl = s["blocks"]
    p = []
    if s.get("status") != "completed":
        p.append(f"status {s.get('status')}")
    if len(bl) != n_blocks:
        p.append(f"{len(bl)} blocks, expected {n_blocks}")
    for k, b in bl.items():
        if b.get("status") != "passed":
            p.append(f"{k}: {b.get('status')}")
        if b.get("cache_reset_verified") is not True:
            p.append(f"{k}: cache reset not verified")
        if b.get("failed_gates"):
            p.append(f"{k}: failed gates {b['failed_gates']}")
        if b.get("rerun_of") or k.endswith("__r2"):
            p.append(f"{k}: rerun")
        if b.get("rc") not in (0, None):
            p.append(f"{k}: rc {b.get('rc')}")
    starts = sorted({str(b.get("server_start")) for b in bl.values()})
    return {"ok": not p, "problems": p, "status": s.get("status"), "blocks": len(bl),
            "passed": sum(b.get("status") == "passed" for b in bl.values()),
            "cache_reset_verified": sum(b.get("cache_reset_verified") is True for b in bl.values()),
            "reruns": sum(bool(b.get("rerun_of")) for b in bl.values()),
            "wall_min": round(sum(float(b.get("wall_s") or 0) for b in bl.values()) / 60, 1),
            "block_server_starts": starts, "stage_server_start": s.get("server_start"),
            "amendment": s.get("amendment"), "mode": s.get("mode"),
            "started_utc": s.get("started_utc"), "completed_utc": s.get("completed_utc")}


def qualification(plat: str) -> dict:
    f = REPO / "experiments" / "x2" / plat / "QUALIFICATION.json"
    if not f.exists():
        return {"ok": False, "problems": ["QUALIFICATION.json missing"]}
    q = jload(f)
    seg = REPO / "reports" / "x2" / plat / "qualification" / "segments.json"
    p = [] if q.get("status") == "pass" else [f"status {q.get('status')}"]
    if not seg.exists():
        p.append("segments.json missing")
    facts = (q.get("phase1") or {}).get("facts") or {}
    return {"ok": not p, "problems": p, "status": q.get("status"), "segments_present": seg.exists(),
            "qualified_server_start": facts.get("process_start_time_seconds"), "sha256": sha(f)}


def rates(plat: str) -> dict:
    f = REPO / "experiments" / "x2" / plat / "RATES.json"
    if not f.exists():
        return {"ok": False, "problems": ["RATES.json missing"]}
    r = jload(f)
    p = [] if r.get("low_feasible") else ["low infeasible"]
    return {"ok": not p, "problems": p, "low": r.get("low"), "low_feasible": r.get("low_feasible"), "sha256": sha(f)}


def phase_pins(plat: str) -> dict:
    a = REPO / "experiments" / "x2" / plat / "PHASE_PINS.json"
    b = REPO / "experiments" / "x2_a2" / plat / "PHASE_PINS.json"
    ca = "calA" in (jload(a).get("phases") or jload(a)) if a.exists() else False
    mb = "main" in (jload(b).get("phases") or jload(b)) if b.exists() else False
    return {"ok": ca and mb, "problems": [] if ca and mb else ["phase pin missing"], "calA_pin": ca, "main_pin": mb}


# ------------------------------------------------------------------------------------------------ main cells
def cell(plat: str, block: str, cid: str, stage_start: object) -> dict:
    rep = REPO / "reports" / "x2" / plat / "main" / cid
    if not (rep / "manifest.json").exists():
        return {"ok": False, "problems": ["report missing"]}
    m = jload(rep / "manifest.json")
    exp = build_x2.PLATFORMS[plat]
    pv = m.get("provenance") or {}
    checks = (m.get("validity") or {}).get("checks") or []
    p: list[str] = []
    if m.get("synthetic_backend") is not False:
        p.append(f"synthetic_backend {m.get('synthetic_backend')}")
    failed = [c["name"] for c in checks if not c.get("passed")]
    failed_fail = [c["name"] for c in checks if c.get("severity") == "fail" and not c.get("passed")]
    if failed_fail:
        p.append(f"fail-severity gates failed: {failed_fail}")
    missing_gates = [g for g in xa.V5_GATES if g not in [c["name"] for c in checks]]
    if missing_gates:
        p.append(f"v5 gates missing: {missing_gates}")
    if m.get("protocol_version") != 5:
        p.append(f"protocol_version {m.get('protocol_version')}")
    if not str(m.get("scenario_id") or "").startswith(f"x2_{plat}_"):
        p.append(f"scenario_id {m.get('scenario_id')}")
    if pv.get("model") != [exp["model"]]:
        p.append(f"model {pv.get('model')}")
    if pv.get("model_revision_server_reported") != exp["revision"]:
        p.append(f"server-reported revision {pv.get('model_revision_server_reported')}")
    vv = pv.get("vllm_version") or []
    if len(vv) != 1 or xa.VLLM_VERSION not in vv[0]:
        p.append(f"vLLM {vv}")
    dirty = [str(x) for x in (pv.get("git_dirty") or [])]   # stored as strings, e.g. ['False']
    if not dirty or any(x.lower() != "false" for x in dirty):
        p.append(f"git_dirty at run time: {dirty}")
    starts = [str(s) for s in (pv.get("server_start") or [])]
    if len(set(starts)) != 1:
        p.append(f"server starts {starts}")
    df = pd.read_csv(rep / "summary.csv", usecols=["run_dir", "arm", "seed", "synthetic_backend", *ANALYSIS_INPUTS])
    seeds = sorted(int(s) for s in df.seed.unique())
    want = xa.expected_seeds(block)
    if seeds != want:
        p.append(f"seeds {seeds[:3]}... != expected {want[:3]}... (n {len(seeds)} vs {len(want)})")
    pairs = df.groupby("seed").arm.apply(lambda a: sorted(a) == ["attack", "control"])
    unpaired = [int(s) for s, ok in pairs.items() if not ok]
    if unpaired:
        p.append(f"seeds without exactly one attack + one control row: {unpaired}")
    if df.synthetic_backend.astype(str).str.lower().isin(["true", "1"]).any():
        p.append("synthetic rows")
    nulls = {c: int(df[c].isna().sum()) for c in ANALYSIS_INPUTS}
    if any(nulls.values()):
        p.append(f"missing analysis inputs: { {k: v for k, v in nulls.items() if v} }")
    runs = [va._resolve_run(d) for d in df.run_dir]
    missing_runs = [rel(r) for r in runs if not r.is_dir()]
    if missing_runs:
        p.append(f"run directories missing: {missing_runs[:3]}")
    snaps = {"available": 0, "pass": 0, "flag": 0, "fail": 0}
    eng_ok = 0
    for r in runs:
        f = r / "x2_host_snapshots.json"
        if f.exists():
            snaps["available"] += 1
            st = jload(f)["flags"]["status"]
            snaps[st] = snaps.get(st, 0) + 1
        ms = r / "metrics_summary.json"
        if ms.exists() and (jload(ms).get("engine_counters") or {}).get("queue_time_seconds_count") is not None:
            eng_ok += 1
    if snaps["available"] != len(runs):
        p.append(f"boundary snapshots {snaps['available']}/{len(runs)}")
    if eng_ok != len(runs):
        p.append(f"engine queue counters {eng_ok}/{len(runs)}")
    if not (rep / "prerun_cache_reset.json").exists():
        p.append("prerun_cache_reset.json missing")
    if stage_start is not None and starts and str(stage_start) != starts[0]:
        p.append(f"cell server start {starts[0]} != stage {stage_start}")
    return {"ok": not p, "problems": p, "cell": cid, "seeds": len(seeds), "expected_seeds": len(want),
            "pairs_complete": not unpaired, "rows": len(df), "run_dirs": len(set(runs)), "gates": len(checks),
            "gates_failed_any_severity": failed, "validity_passed": (m.get("validity") or {}).get("passed"),
            "server_start": starts[0] if starts else None, "model": pv.get("model"),
            "revision": pv.get("model_revision_server_reported"), "vllm": vv, "git_sha": pv.get("git_sha"),
            "snapshots": snaps, "engine_counters": f"{eng_ok}/{len(runs)}", "missing_inputs": nulls,
            "manifest_sha256": sha(rep / "manifest.json"), "summary_csv_sha256": sha(rep / "summary.csv")}


# ------------------------------------------------------------------------------------------------ amendments
def a2_validation(plat: str) -> dict:
    f = REPO / "reports" / "x2_a2" / f"A2_VALIDATION_{plat}.json"
    if not f.exists():
        return {"ok": False, "problems": ["A2 validation record missing"]}
    r = jload(f)
    p = []
    for k, v in r["summary"].items():
        if k.endswith("_orig"):
            continue
        pairs = v.values() if isinstance(v, dict) else [v]
        if any(a != b for a, b in pairs):
            p.append(f"{k}: {v}")
    if not r["frozen_offline_freeze"]["a2"]["passed"]:
        p.append("A2 frozen offline freeze did not pass")
    return {"ok": not p, "problems": p, "sha256": sha(f)}


def counter(plat: str) -> dict:
    out, p = {}, []
    want = "X2-A3" if build_x2.PLATFORMS[plat]["model"].startswith("mistralai/") else "frozen"
    for ph in ("calA", "main"):
        rc, txt = sh("scripts/x2_counter_check.py", "--platform", plat, "--phase", ph)
        last = txt.splitlines()[-1] if txt else ""
        out[ph] = {"rc": rc, "last": last}
        if rc != 0 or (want == "X2-A3") != ("X2-A3" in last):
            p.append(f"{ph}: {last[:160]}")
    return {"ok": not p, "problems": p, "expected_counter": want, **out}


def a4_audit(plat: str) -> dict:
    if not plat.startswith("g0"):
        return {"ok": True, "applicable": False, "problems": []}
    dirs = sorted(str(d) for d in (REPO / "results").glob(f"x2_{plat}_*") if d.is_dir())
    rc, txt = sh("scripts/x2_a4_validate.py", "--audit-results", *dirs)
    return {"ok": rc == 0 and len(dirs) == 20, "applicable": True, "run_dirs": len(dirs),
            "problems": [] if rc == 0 and len(dirs) == 20 else [re.sub(r"\d+\.\d+\.\d+\.\d+", "<addr>", txt[-300:])]}


# ------------------------------------------------------------------------------------------------ checksums
def checksum_lists(plat: str) -> dict:
    roots = [REPO / "reports" / "x2" / plat]
    lists = sorted(f for r in roots for f in r.rglob("*SHA256SUMS*") if f.is_file())
    lists += sorted(f for f in (REPO / "reports").glob(f"x2_a[56]/*/evidence/{plat}_*SHA256SUMS") if f.is_file())
    res, files, bad = [], 0, []
    mirror = {"checked": 0, "equal": 0}
    for lf in lists:
        n = mism = miss = 0
        for ln in lf.read_text().splitlines():
            if not ln.strip():
                continue
            h, _, path = ln.partition("  ")
            if not HEX64.match(h):
                continue
            n += 1
            cands = [lf.parent / path, REPO / path, REPO / "results" / path]   # G1 RUNS lists are results-relative
            f = next((c for c in cands if c.is_file()), None)
            aws = REPO / "results" / "aws" / path                               # the S3 mirror (G1 only)
            if f is not None and f.parent != aws.parent and aws.is_file():
                mirror["checked"] += 1
                mirror["equal"] += sha(aws) == h
            if f is None:
                miss += 1
                bad.append(f"{rel(lf)}: missing {path}")
            elif sha(f) != h:
                mism += 1
                bad.append(f"{rel(lf)}: mismatch {path}")
        files += n
        res.append({"list": rel(lf), "files": n, "mismatch": mism, "missing": miss})
    if mirror["checked"] != mirror["equal"]:
        bad.append(f"S3 mirror results/aws differs for {mirror['checked'] - mirror['equal']} files")
    return {"ok": not bad and bool(lists), "problems": bad[:20], "lists": res, "files_verified": files,
            "s3_mirror_results_aws": mirror}


# ------------------------------------------------------------------------------------------------ A5 / A6
def authorization(amend: str, d: str, aid: str) -> dict:
    a = REPO / "experiments" / d / "authorizations" / f"{aid}.json"
    s = REPO / "experiments" / d / "authorizations" / f"{aid}.SEAL.json"
    au = REPO / "reports" / d / aid / "AUDIT.jsonl"
    live = Path.home() / ".quotashift" / d[3:] / aid / "AUDIT.jsonl"
    p = []
    seal = jload(s) if s.exists() else {}
    if not a.exists() or seal.get("auth_sha256") != sha(a):
        p.append("seal does not match authorization")
    if seal.get("token") != f"{d}_authorize_{aid}":
        p.append("seal token")
    if not (REPO / "reports" / d / aid / "CONSUMED.json").exists():
        p.append("not consumed")
    ev = [json.loads(ln) for ln in au.read_text().splitlines() if ln.strip()] if au.exists() else []
    if not ev:
        p.append("audit log missing")
    if live.exists() and live.read_bytes() != au.read_bytes():
        p.append("committed audit log differs from the live log")
    passed = [e["step"] for e in ev if e["event"] == "step_passed"]
    failed = [(e["step"], e.get("problems")) for e in ev if e["event"] == "step_failed"]
    stopped = [e.get("problems") for e in ev if e["event"] == "stopped"]
    completed = any(e["event"] == "campaign_completed" for e in ev)
    auth = jload(a) if a.exists() else {}
    return {"ok": not p, "problems": p, "amendment": amend, "auth_id": aid, "scope": auth.get("scope"),
            "steps": len(auth.get("steps", [])), "steps_passed": len(passed), "steps_failed": failed,
            "stopped": stopped, "completed": completed, "auth_sha256": sha(a) if a.exists() else None,
            "live_audit_identical": live.exists() and live.read_bytes() == au.read_bytes()}


# ------------------------------------------------------------------------------------------------ report
def audit() -> dict:
    res: dict = {"generated_utc": datetime.now(UTC).isoformat(),
                 "git_head": subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO, capture_output=True,
                                            text=True).stdout.strip(), "pins": pins(), "platforms": {}}
    exp = xa.expected_cells()
    for plat in PLATFORMS:
        st_main = stage(plat, "main", 4)
        pr = {"model": build_x2.PLATFORMS[plat]["model"], "revision": build_x2.PLATFORMS[plat]["revision"],
              "qualification": qualification(plat), "calA": stage(plat, "calA", 6), "rates": rates(plat),
              "phase_pins": phase_pins(plat), "main": st_main,
              "cells": {b: cell(plat, b, cid, st_main.get("stage_server_start")) for b, cid in exp[plat].items()},
              "a2_validation": a2_validation(plat), "counter": counter(plat), "a4_transport": a4_audit(plat),
              "checksums": checksum_lists(plat)}
        ss = {c.get("server_start") for c in pr["cells"].values()}
        pr["main_server_identity"] = {"ok": len(ss) == 1 and None not in ss, "server_starts": sorted(map(str, ss)),
                                      "problems": [] if len(ss) == 1 and None not in ss else [f"starts {ss}"]}
        pr["ok"] = all(v.get("ok", True) for k, v in pr.items() if isinstance(v, dict) and k != "cells") and all(
            c["ok"] for c in pr["cells"].values())
        res["platforms"][plat] = pr
    res["authorizations"] = {aid: authorization(am, d, aid) for am, d, aid in AUTHS}
    res["ok"] = (all(v["ok"] for v in res["pins"].values()) and all(p["ok"] for p in res["platforms"].values())
                 and all(a["ok"] for a in res["authorizations"].values()))
    return res


def render(r: dict) -> str:
    Y = lambda b: "✅" if b else "❌"  # noqa: E731
    L = ["# X2 final evidence audit (machine record)", "",
         f"Generated {r['generated_utc']} at `{r['git_head'][:7]}` by `scripts/x2_final_audit.py` (read-only, "
         "outcome-blind). **Overall: " + ("PASS" if r["ok"] else "PROBLEMS") + "**", "", "## Pins", "",
         "| Check | Result |", "|---|---|"]
    L += [f"| `{k} --check` | {Y(v['ok'])} {v['last']} |" for k, v in r["pins"].items()]
    L += ["", "## Platforms", "", "| | " + " | ".join(r["platforms"]) + " |", "|---" * (len(r["platforms"]) + 1) + "|"]
    P = r["platforms"]

    def row(name: str, f) -> None:  # noqa: ANN001
        L.append(f"| {name} | " + " | ".join(f(p) for p in P.values()) + " |")
    row("model", lambda p: p["model"].split("/")[-1])
    row("qualification", lambda p: f"{Y(p['qualification']['ok'])} {p['qualification'].get('status')}")
    row("calA stage", lambda p: f"{Y(p['calA']['ok'])} {p['calA'].get('passed')}/{p['calA'].get('blocks')} passed, "
                                f"{p['calA'].get('cache_reset_verified')} resets, {p['calA'].get('reruns')} reruns")
    row("low rate (tok/s)", lambda p: f"{Y(p['rates']['ok'])} {p['rates'].get('low')}")
    row("phase pins calA / main", lambda p: f"{Y(p['phase_pins']['ok'])}")
    row("main stage", lambda p: f"{Y(p['main']['ok'])} {p['main'].get('passed')}/{p['main'].get('blocks')} passed, "
                                f"{p['main'].get('cache_reset_verified')} resets, {p['main'].get('reruns')} reruns")
    for b in ("X2a", "X2b", "X2c", "X2d"):
        row(f"cell {b}", lambda p, b=b: f"{Y(p['cells'][b]['ok'])} {p['cells'][b].get('seeds')}/"
                                        f"{p['cells'][b].get('expected_seeds')} seeds paired, "
                                        f"{p['cells'][b].get('gates')} gates")
    row("main server identity", lambda p: Y(p["main_server_identity"]["ok"]))
    row("A2 validation", lambda p: Y(p["a2_validation"]["ok"]))
    row("token counter", lambda p: f"{Y(p['counter']['ok'])} {p['counter']['expected_counter']}")
    row("A4 transport audit", lambda p: f"{Y(p['a4_transport']['ok'])} "
                                        + (f"{p['a4_transport']['run_dirs']} runs" if p['a4_transport'].get('applicable')
                                           else "n/a (G1)"))
    row("checksum lists", lambda p: f"{Y(p['checksums']['ok'])} {len(p['checksums']['lists'])} lists, "
                                    f"{p['checksums']['files_verified']} files"
                                    + (f" (+{p['checksums']['s3_mirror_results_aws']['equal']} S3-mirror copies equal)"
                                       if p['checksums']['s3_mirror_results_aws']['checked'] else ""))
    L += ["", "## Authorizations (A5 / A6)", "", "| id | amendment | scope | steps passed | outcome | seal / audit |",
          "|---|---|---|---|---|---|"]
    for a in r["authorizations"].values():
        out = "completed" if a["completed"] else ("stopped: " + "; ".join(
            str(x)[:90] for x in [*(f for _, f in a["steps_failed"]), *a["stopped"]]))
        L.append(f"| `{a['auth_id']}` | {a['amendment']} | {a['scope']} | {a['steps_passed']}/{a['steps']} | {out} | "
                 f"{Y(a['ok'])} |")
    probs = [(p, k, x) for p, pr in P.items() for k, v in pr.items() if isinstance(v, dict) and k != "cells"
             for x in v.get("problems", [])]
    probs += [(p, f"cell {b}", x) for p, pr in P.items() for b, c in pr["cells"].items() for x in c["problems"]]
    L += ["", "## Problems", ""] + ([f"- {p} {k}: {x}" for p, k, x in probs] or ["None."])
    return "\n".join(L) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args()
    r = audit()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "FINAL_EVIDENCE_AUDIT.json").write_text(json.dumps(r, indent=1, default=str) + "\n")
    (out / "FINAL_EVIDENCE_AUDIT_MACHINE.md").write_text(render(r))
    print("PASS" if r["ok"] else "PROBLEMS", "->", rel(out))
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
