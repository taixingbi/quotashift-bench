"""X2 G0 network + host readiness check (READ-ONLY; docs/X2_DEPLOYMENT_READINESS.md B-X2-1/B-X2-2; Phase B).

    uv run python scripts/x2_network_readiness.py --host gpu-node-2 [--pings 200] [--label after-ethernet]

Changes nothing on either machine. Measures and reports (no addresses or user names in the output):
  * runner side: the interface that routes to the GPU host and its hardware type (macOS networksetup / Linux sysfs)
  * host side (ssh, read-only): the interface that routes back to the runner, wireless or not, link speed, operstate
  * ICMP RTT to the host: median, p95, sd, min, max, loss (N pings at 0.2 s), vs the X1/X2-audit Wi-Fi baseline
  * HTTP RTT to the vLLM /health endpoint (the measured path), 50 sequential GETs, if the server answers. The URL is
    the X2-A4 effective backend for the G0 targets (http://10.10.10.2:8000; docs/PROTOCOL_X2_AMENDMENT_A4.md), or
    the frozen target-file URL with --http-url frozen; the record states which (`http_health_url`)
  * HTTP path evidence (host side, read-only): while one keep-alive /health connection is open, the TCP peers of
    port 8000 classified as wired-subnet or not, and the rx/tx byte deltas of every host interface over the probe.
    An ssh or ICMP path alone does not show which interface the workload uses; this does
  * host readiness: k3s agent, unattended-upgrades / apt timers, sysstat timer, desktop session, NVIDIA driver,
    GPU processes, vLLM process start, MemAvailable, load, and one x2_host_snapshot inventory hash
Readiness rule (B-X2-1, unchanged): BOTH ends wired. The RTT numbers are reported, never used to relax that rule.
Writes reports/x2/readiness/<UTC>_<label>.json.
"""

from __future__ import annotations

import argparse
import json
import math
import platform
import re
import statistics as st
import subprocess
import time
from datetime import UTC, datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "reports" / "x2" / "readiness"
WIFI_BASELINE_SD_MS = 22.5          # docs/X2_HOST_AUDIT.md (2026-11-25, 100 echoes over Wi-Fi at both ends)
IPV4 = re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}\b")


def sh(cmd: list[str], timeout: int = 60) -> str:
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    return r.stdout


def ssh(host: str, cmd: str, timeout: int = 60) -> str:
    return sh(["ssh", "-o", "BatchMode=yes", host, cmd], timeout)


def host_addr(host: str) -> str:
    out = sh(["ssh", "-G", host])
    return next((ln.split()[1] for ln in out.splitlines() if ln.startswith("hostname ")), host)


def hardware_port(listing: str, dev: str) -> str | None:
    """Hardware Port name for `dev` in `networksetup -listallhardwareports` output (which starts with a blank line)."""
    for block in listing.strip().split("\n\n"):
        lines = [ln.strip() for ln in block.strip().splitlines()]
        if f"Device: {dev}" in lines and lines[0].startswith("Hardware Port: "):
            return lines[0].split(": ", 1)[1]
    return None


def runner_interface(addr: str) -> dict:
    if platform.system() == "Darwin":
        dev = next((ln.split()[-1] for ln in sh(["route", "-n", "get", addr]).splitlines() if "interface:" in ln), None)
        port = hardware_port(sh(["networksetup", "-listallhardwareports"]), dev) if dev else None
        wired = port is not None and not re.search(r"wi-?fi|airport|wireless", port, re.I)
        return {"device": dev, "hardware_port": port, "wired": wired}
    dev = re.search(r" dev (\S+)", sh(["ip", "route", "get", addr]))
    d = dev.group(1) if dev else None
    wireless = bool(d) and Path(f"/sys/class/net/{d}/wireless").exists()
    return {"device": d, "hardware_port": "wireless" if wireless else "wired", "wired": bool(d) and not wireless}


def host_interface(host: str) -> dict:
    out = ssh(host, "RIP=${SSH_CLIENT%% *}; DEV=$(ip route get \"$RIP\" | sed -n 's/.* dev \\([^ ]*\\).*/\\1/p' | head -1); "
                    "echo dev=$DEV; [ -d /sys/class/net/$DEV/wireless ] && echo wireless=1 || echo wireless=0; "
                    "echo speed=$(cat /sys/class/net/$DEV/speed 2>/dev/null); echo state=$(cat /sys/class/net/$DEV/operstate)")
    kv = dict(ln.split("=", 1) for ln in out.split() if "=" in ln)
    return {"device": kv.get("dev"), "wireless": kv.get("wireless") == "1", "wired": kv.get("wireless") == "0",
            "speed_mbps": int(kv["speed"]) if kv.get("speed", "").lstrip("-").isdigit() and int(kv["speed"]) > 0 else None,
            "operstate": kv.get("state")}


def rtt_stats(xs: list[float], sent: int) -> dict:
    if not xs:
        return {"n": 0, "loss": 1.0}
    s = sorted(xs)
    return {"n": len(xs), "sent": sent, "loss": 1 - len(xs) / sent, "median_ms": st.median(s),
            "p95_ms": s[max(0, math.ceil(0.95 * len(s)) - 1)], "sd_ms": st.stdev(s) if len(s) > 1 else 0.0,
            "min_ms": s[0], "max_ms": s[-1]}


def icmp(addr: str, n: int) -> dict:
    out = sh(["ping", "-c", str(n), "-i", "0.2", addr], timeout=n + 30)
    return rtt_stats([float(m) for m in re.findall(r"time=([\d.]+) ms", out)], n)


def http(base: str, n: int = 50) -> dict:
    import httpx
    xs = []
    for _ in range(n):
        t0 = time.perf_counter()
        try:
            httpx.get(base + "/health", timeout=5)
            xs.append((time.perf_counter() - t0) * 1000)
        except httpx.HTTPError:
            pass
    return rtt_stats(xs, n)


WIRED_PREFIX = "10.10.10."   # 10.10.10.0/24, the dedicated G0 wired network (no gateway, not routed)


def iface_bytes(host: str) -> dict:
    out = ssh(host, "for d in /sys/class/net/*; do n=${d##*/}; [ $n = lo ] && continue; "
                    "w=0; [ -d $d/wireless ] && w=1; echo $n $w $(cat $d/statistics/rx_bytes) $(cat $d/statistics/tx_bytes); done")
    res = {}
    for ln in out.splitlines():
        f = ln.split()
        if len(f) == 4 and f[2].isdigit() and f[3].isdigit():
            res[f[0]] = {"wireless": f[1] == "1", "rx": int(f[2]), "tx": int(f[3])}
    return res


def http_path_evidence(host: str, base: str, n: int = 200) -> dict:
    """Which host interface carries the HTTP path to `base` (no addresses recorded)."""
    import httpx
    b0 = iface_bytes(host)
    with httpx.Client(timeout=5) as c:
        ok = 0
        for _ in range(n):
            try:
                ok += c.get(base + "/health").status_code == 200
            except httpx.HTTPError:
                pass
        peers = ssh(host, "ss -Htn state established '( sport = :8000 )' | awk '{print $NF}'").split()
    b1 = iface_bytes(host)
    delta = {d: {"wireless": b1[d]["wireless"], "rx_bytes": b1[d]["rx"] - b0[d]["rx"], "tx_bytes": b1[d]["tx"] - b0[d]["tx"]}
             for d in b1 if d in b0}
    wired = sum(v["rx_bytes"] for v in delta.values() if not v["wireless"])
    wifi = sum(v["rx_bytes"] for v in delta.values() if v["wireless"])
    pk = [p.rsplit(":", 1)[0].strip("[]") for p in peers]
    return {"gets_ok": ok, "gets": n, "iface_byte_deltas": delta,
            "port8000_peers_wired_subnet": sum(p.startswith(WIRED_PREFIX) for p in pk),
            "port8000_peers_other": sum(not p.startswith(WIRED_PREFIX) for p in pk),
            "rx_bytes_wired_ifaces": wired, "rx_bytes_wireless_ifaces": wifi,
            "http_on_wired": ok > 0 and sum(p.startswith(WIRED_PREFIX) for p in pk) > 0 and wired > wifi,
            "note": "deltas include the ssh sessions of this check; peers sampled once with the keep-alive open"}


def host_state(host: str) -> dict:
    q = ("for u in k3s-agent unattended-upgrades apt-daily.timer apt-daily-upgrade.timer sysstat-collect.timer gdm; do "
         "printf '%s=%s/%s\\n' $u $(systemctl is-active $u 2>/dev/null) $(systemctl is-enabled $u 2>/dev/null); done; "
         "echo driver=$(nvidia-smi --query-gpu=driver_version --format=csv,noheader 2>/dev/null | head -1); "
         "echo gpu_util=$(nvidia-smi --query-gpu=utilization.gpu --format=csv,noheader,nounits 2>/dev/null | head -1); "
         "echo gpu_procs=$(nvidia-smi --query-compute-apps=process_name --format=csv,noheader 2>/dev/null | tr '\\n' ','); "
         "echo vllm_etimes=$(ps -o etimes= -p $(pgrep -u $USER -f 'vllm serv[e]' | head -1) 2>/dev/null | tr -d ' '); "
         "echo memavail_kb=$(awk '/MemAvailable/{print $2}' /proc/meminfo); echo load=$(cut -d' ' -f1-3 /proc/loadavg); "
         "echo samplers=$(pgrep -fc '[x][12]_host_s' || true)")
    out = ssh(host, q)
    kv = dict(ln.split("=", 1) for ln in out.splitlines() if "=" in ln)
    return dict(kv)


def inventory(host: str) -> dict:
    r = subprocess.run(["ssh", "-o", "BatchMode=yes", host, "python3", "-", "--no-timers"],
                       input=(REPO / "scripts" / "x2_host_snapshot.py").read_text(), capture_output=True, text=True,
                       timeout=60)
    s = json.loads(r.stdout)
    return {"inventory_sha256": s["inventory_sha256"], "n_processes": sum(s["inventory"].values()),
            "names": sorted(s["inventory"]), "vllm_pids_found": all(s["pids"].values())}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--host", required=True, help="ssh alias of the G0 host")
    ap.add_argument("--pings", type=int, default=200)
    ap.add_argument("--label", default="check")
    ap.add_argument("--target", default="x2-g0-qwen")
    ap.add_argument("--http-url", choices=("effective", "frozen"), default="effective",
                    help="effective: X2-A4 wired URL for G0 targets (default); frozen: the pinned target-file URL")
    a = ap.parse_args()
    import yaml

    from quotashift.x2 import transport_a4 as A4
    addr = host_addr(a.host)
    frozen = yaml.safe_load((REPO / "configs" / "targets" / f"{a.target}.yaml").read_text())["backend_url"].rstrip("/")
    eff = A4.effective_backend_url(a.target)
    base = eff if (a.http_url == "effective" and eff) else frozen
    url_kind = ("X2-A4 effective backend (wired network)" if base == eff else
                "frozen target-file backend_url (gpu-node-2 Wi-Fi)" if base == A4.FROZEN_URL else "frozen target-file backend_url")
    rec: dict = {"utc": datetime.now(UTC).isoformat(), "label": a.label, "rule": "B-X2-1: both ends wired (unchanged)",
                 "runner": runner_interface(addr), "host": host_interface(a.host), "icmp": icmp(addr, a.pings),
                 "http_health": http(base), "http_health_url": url_kind, "http_health_target": a.target,
                 "http_path": http_path_evidence(a.host, base),
                 "host_state": host_state(a.host), "inventory": inventory(a.host),
                 "wifi_baseline_icmp_sd_ms": WIFI_BASELINE_SD_MS}
    rec["network_ready"] = bool(rec["runner"]["wired"] and rec["host"]["wired"])
    text = json.dumps(rec, indent=1)
    assert not IPV4.search(text), "an address leaked into the readiness record"
    OUT.mkdir(parents=True, exist_ok=True)
    f = OUT / f"{rec['utc'][:19].replace(':', '')}_{a.label}.json"
    f.write_text(text + "\n")
    i, h = rec["icmp"], rec["http_health"]
    print(f"runner {rec['runner']['hardware_port']} ({'wired' if rec['runner']['wired'] else 'NOT wired'}); "
          f"host {'wireless' if rec['host']['wireless'] else 'wired'} {rec['host']['speed_mbps']} Mb/s {rec['host']['operstate']}")
    print(f"ICMP n={i.get('n')} loss={i.get('loss', 1):.1%} median {i.get('median_ms', float('nan')):.2f} p95 "
          f"{i.get('p95_ms', float('nan')):.2f} sd {i.get('sd_ms', float('nan')):.2f} ms (Wi-Fi baseline sd {WIFI_BASELINE_SD_MS})")
    print(f"HTTP /health n={h.get('n')} median {h.get('median_ms', float('nan')):.2f} p95 {h.get('p95_ms', float('nan')):.2f} "
          f"sd {h.get('sd_ms', float('nan')):.2f} ms  [{url_kind}]")
    hp = rec["http_path"]
    print(f"HTTP path: port-8000 peers wired {hp['port8000_peers_wired_subnet']} / other {hp['port8000_peers_other']}; "
          f"rx bytes wired {hp['rx_bytes_wired_ifaces']} vs wireless {hp['rx_bytes_wireless_ifaces']} "
          f"-> http_on_wired {hp['http_on_wired']}")
    print(f"network_ready (both wired): {rec['network_ready']}  -> {f.relative_to(REPO)}")
    return 0 if rec["network_ready"] else 4


if __name__ == "__main__":
    raise SystemExit(main())
