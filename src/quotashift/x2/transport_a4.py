"""X2 Amendment A4 (DRAFT): G0 wired transport (docs/PROTOCOL_X2_AMENDMENT_A4.md).

The X2 Freeze 1 target files `configs/targets/x2-g0-{qwen,mistral}.yaml` pin `backend_url` to the gpu-node-2 Wi-Fi
address. A4 leaves those bytes (and every other pin) unchanged and overlays exactly one field at load time:

    backend_url  http://192.168.86.176:8000  ->  http://10.10.10.2:8000     (x2-g0-qwen, x2-g0-mistral only)

It is applied by `quotashift.targets.load_target`, the single loader behind every X2 execution path (qualification,
trace freezes, stage drivers, the `quotashift experiment` block subprocesses, tokenizer calls, /metrics, cache reset
and server-identity probes all take the URL from the loaded `TargetProfile`).

Fail-closed rules, for the two G0 target names only:
  * `QUOTASHIFT_X2_TRANSPORT` unset            -> TransportRefused (never a silent Wi-Fi run);
  * set to any value other than `X2-A4`        -> TransportRefused;
  * the target file bytes differ from the X2 Freeze 1 pin, or its URL is not the expected frozen one -> refused;
  * the A4 manifest is missing or any A4-pinned file changed -> refused (no live use of a draft amendment);
  * `QUOTASHIFT_X2_SSH_HOST` set but not resolving (`ssh -G`, local config only) to 10.10.10.2 -> refused.
Every other target is returned byte-for-byte as loaded; the variable has no effect on it (any value other than
`X2-A4` is still refused, so a typo cannot pass silently).
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[3]
AMENDMENT = "X2-A4"
ENV = "QUOTASHIFT_X2_TRANSPORT"
SSH_ENV = "QUOTASHIFT_X2_SSH_HOST"
FROZEN_URL = "http://192.168.86.176:8000"     # value in the X2 Freeze 1 target files (gpu-node-2 Wi-Fi)
WIRED_HOST = "10.10.10.2"                     # gpu-node-2 enp12s0, wired 10.10.10.0/24 (no gateway, not routed)
WIRED_URL = f"http://{WIRED_HOST}:8000"
# X2 Freeze 1 pins (experiments/x2/FROZEN_SHA256.json); the overlay applies only to these exact bytes.
SCOPE = {
    "x2-g0-qwen": "e20f5e4d0c318aac253bea8f70b4aa58c67f23352b2df2b35df6b464b4cc4144",
    "x2-g0-mistral": "0cbb88dc23b0455f02f290ea12546e9340111d5699ac65b41802449e90faee03",
}
MANIFEST = REPO / "experiments" / "x2_a4" / "AMENDMENT_A4_SHA256.json"
FILES = (
    "docs/PROTOCOL_X2_AMENDMENT_A4.md",
    "src/quotashift/x2/transport_a4.py", "src/quotashift/targets.py",
    "scripts/pin_x2_a4.py", "scripts/x2_a4_validate.py",
)
EARLIER = ("experiments/v5/FROZEN_SHA256.json", "experiments/x2/FROZEN_SHA256.json",
           "experiments/x2_a2/AMENDMENT_A2_SHA256.json", "experiments/x2_a3/AMENDMENT_A3_SHA256.json",
           "experiments/x1/FROZEN_SHA256.json", "experiments/x1/AMENDMENT_A1_SHA256.json")


class TransportRefused(ValueError):
    """A G0 target was loaded without a valid, frozen X2-A4 wired transport."""


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def identity() -> dict[str, Any]:
    return {"amendment": AMENDMENT, "transport": "wired 10.10.10.0/24", "backend_url": WIRED_URL,
            "replaces": FROZEN_URL, "scope": sorted(SCOPE)}


def freeze_problems(manifest: Path | None = None) -> list[str]:
    """Self-contained A4 pin check (the loader's gate). `scripts/pin_x2_a4.py --check` adds the full earlier chain."""
    m_path = manifest or MANIFEST
    if not m_path.exists():
        return [f"{m_path.name} missing: the X2-A4 freeze has not been made (owner approval x2_amend_a4)"]
    m = json.loads(m_path.read_text())
    p = [f"{r} changed since the A4 freeze" for r, h in m.get("files", {}).items()
         if not (REPO / r).exists() or _sha(REPO / r) != h]
    p += [f"earlier manifest {r} changed since the A4 freeze" for r, h in m.get("earlier_manifests_sha256", {}).items()
          if not (REPO / r).exists() or _sha(REPO / r) != h]
    if set(m.get("files", {})) != set(FILES):
        p.append("A4 manifest file list differs from transport_a4.FILES")
    return p


def ssh_hostname(alias: str) -> str | None:
    """What `ssh` would connect to for `alias` (`ssh -G` parses local config only; no network traffic)."""
    try:
        r = subprocess.run(["ssh", "-G", alias], capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        return None
    for ln in r.stdout.splitlines():
        k, _, v = ln.partition(" ")
        if k == "hostname":
            return v.strip()
    return None


def ssh_problems() -> list[str]:
    host = os.environ.get(SSH_ENV)
    if not host:
        return []          # the frozen live drivers refuse a G0 stage without it; trace freezes do not use ssh
    got = ssh_hostname(host)
    if got != WIRED_HOST:
        return [f"{SSH_ENV} resolves to {'an unresolvable host' if got is None else 'a non-wired address'}, "
                f"not {WIRED_HOST} (use a wired alias or the wired address)"]
    return []


def effective_backend_url(name: str) -> str | None:
    """The A4 URL for an in-scope target (None otherwise). Pure: for readiness/validation, not a gate."""
    return WIRED_URL if name in SCOPE else None


def apply(name: str, raw: dict[str, Any], path: Path, *, manifest: Path | None = None) -> dict[str, Any]:
    """The loader hook. Out-of-scope targets: returned unchanged. In-scope: fail closed or return the overlay."""
    val = os.environ.get(ENV)
    if val is not None and val != AMENDMENT:
        raise TransportRefused(f"{ENV}={val!r} is not a known transport amendment (only {AMENDMENT!r})")
    if name not in SCOPE:
        return raw
    if val is None:
        raise TransportRefused(
            f"target {name}: the frozen file carries the Wi-Fi backend_url; G0 runs only over the wired network. "
            f"Set {ENV}={AMENDMENT} (docs/PROTOCOL_X2_AMENDMENT_A4.md)")
    p: list[str] = []
    if _sha(path) != SCOPE[name]:
        p.append(f"{path.name} differs from its X2 Freeze 1 pin")
    if str(raw.get("backend_url", "")).rstrip("/") != FROZEN_URL:
        p.append(f"{path.name} backend_url is not the frozen value A4 replaces")
    p += freeze_problems(manifest)
    p += ssh_problems()
    if p:
        raise TransportRefused(f"target {name} ({AMENDMENT}): " + "; ".join(p))
    out = {**raw, "backend_url": WIRED_URL}
    if set(out) != set(raw) or {k for k in out if out[k] != raw[k]} != {"backend_url"}:
        raise TransportRefused(f"target {name}: A4 overlay would change more than backend_url")
    return out
