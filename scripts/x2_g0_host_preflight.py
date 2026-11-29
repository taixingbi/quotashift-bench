"""X2 G0 read-only host preflight of gpu-node-2 (Phase 3; docs/X2_AMENDMENT_A4_REVIEW.md). Changes nothing.

    uv run python scripts/x2_g0_host_preflight.py --host tb@10.10.10.2

Reads, over ssh: the vLLM 0.17.1 env versions; the running `vllm serve` (model, revision, flags and environment vs the
frozen G0 start template scripts/x1_g0_server.sh); both cached model snapshots (and the Mistral tokenizer hash vs the
A3 reference); GPU state and compute processes; the B-X2-2 units; k3s-agent log churn; memory and load; and one
x2_host_snapshot run (the ssh snapshot transport). Writes reports/x2/readiness/<UTC>_host-preflight-gpu-node-2.json
with no addresses or user names (the bind-all flag is stored as `<any>`).
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
from datetime import UTC, datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "reports" / "x2" / "readiness"
IPV4 = re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}\b")
HUB = "~/.cache/huggingface/hub"
MODELS = (("Qwen/Qwen2.5-7B-Instruct", "a09a35458c702b33eeacc393d103063234e8bc28"),
          ("mistralai/Mistral-7B-Instruct-v0.3", "c170c708c41dac9275d15a8fff4eca08d52bab71"))
UNITS = ("k3s-agent unattended-upgrades apt-daily.timer apt-daily-upgrade.timer sysstat-collect.timer "
         "fwupd-refresh.timer anacron.timer man-db.timer motd-news.timer update-notifier-download.timer "
         "dpkg-db-backup.timer logrotate.timer fstrim.timer gdm")
TEMPLATE_ENV = {"VLLM_SERVER_DEV_MODE": "1", "CUDA_VISIBLE_DEVICES": "0", "HF_HUB_OFFLINE": "1",
                "VLLM_NO_USAGE_STATS": "1", "HF_HUB_DISABLE_TELEMETRY": "1"}


def ssh(host: str, cmd: str) -> str:
    return subprocess.run(["ssh", "-o", "BatchMode=yes", host, cmd], capture_output=True, text=True,
                          timeout=120).stdout.strip()


def template_flags() -> list[str]:
    tmpl = (REPO / "scripts" / "x1_g0_server.sh").read_text()
    m = re.search(r'--host 0\.0\.0\.0 --port 8000 \\\n\s+(.*?) \\\n\s+(.*?) "\$\{EXTRA', tmpl, re.S)
    if m is None:
        raise SystemExit("could not parse the G0 start template")
    return ("--host 0.0.0.0 --port 8000 " + " ".join(m.groups())).split()


def running_server(host: str) -> dict:
    cmd = ssh(host, "pgrep -af 'vllm serv[e]' | head -1").split()
    if "serve" not in cmd:
        return {"running": False}
    i = cmd.index("serve")
    model, rest = cmd[i + 1], cmd[i + 2:]
    rev = rest[rest.index("--revision") + 1] if "--revision" in rest else None
    flags = [x for j, x in enumerate(rest) if x != "--revision" and not (j > 0 and rest[j - 1] == "--revision")]
    pid = ssh(host, "pgrep -f 'vllm serv[e]' | head -1")
    keys = "|".join(TEMPLATE_ENV)
    env = dict(ln.split("=", 1) for ln in ssh(host, f"tr '\\0' '\\n' < /proc/{pid}/environ | grep -E '^({keys})='")
               .splitlines() if "=" in ln)
    tflags = template_flags()
    return {"running": True, "model": model, "revision": rev, "flags": flags, "template_flags": tflags,
            "flags_equal_g0_template": flags == tflags, "env": env, "env_equal_template": env == TEMPLATE_ENV,
            "etimes_s": int(ssh(host, f"ps -o etimes= -p {pid}") or 0), "started_by_this_check": False}


def snapshots(host: str) -> dict:
    out: dict = {}
    for model, rev in MODELS:
        d = f"{HUB}/models--{model.replace('/', '--')}/snapshots/{rev}"
        out[model] = {"revision": rev, "present": ssh(host, f"test -d {d} && echo y") == "y",
                      "files": ssh(host, f"ls {d}").split(), "size": ssh(host, f"du -shL {d} | cut -f1")}
        if model.startswith("mistralai/"):
            out[model]["tokenizer_model_v3_sha256_16"] = ssh(host, f"sha256sum {d}/tokenizer.model.v3 | cut -c1-16")
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--host", required=True, help="wired ssh destination of gpu-node-2")
    a = ap.parse_args()
    h = a.host
    units = dict(ln.split("=", 1) for ln in ssh(h, f"for u in {UNITS}; do printf '%s=%s/%s\\n' $u "
                                                   "$(systemctl is-active $u) $(systemctl is-enabled $u); done")
                 .splitlines() if "=" in ln)
    ver = ssh(h, "~/miniconda3/envs/vllm0171/bin/python -c 'import vllm,torch,transformers;"
                 "print(vllm.__version__,torch.__version__,transformers.__version__)'").split() + [None] * 3
    mem = dict(re.findall(r"(\w+):\s+(\d+) kB", ssh(h, "cat /proc/meminfo")))
    snap = subprocess.run(["ssh", "-o", "BatchMode=yes", h, "python3", "-", "--no-timers"],
                          input=(REPO / "scripts" / "x2_host_snapshot.py").read_text(), capture_output=True,
                          text=True, timeout=60)
    sj = json.loads(snap.stdout) if snap.returncode == 0 else {}
    ref = REPO / "reports" / "x2_a3" / "ref" / "tokenizer.model.v3"
    rec = {
        "utc": datetime.now(UTC).isoformat(), "label": "host-preflight-gpu-node-2 (read-only; X2 G0 Phase 3)",
        "ssh_destination": "explicit wired address (alias gpu-node-2 still resolves to Wi-Fi)",
        "vllm_env": {"vllm": ver[0], "torch": ver[1], "transformers": ver[2]},
        "running_server": running_server(h), "snapshots": snapshots(h),
        "a3_reference_tokenizer_sha256_16": (subprocess.run(["shasum", "-a", "256", str(ref)], capture_output=True,
                                                            text=True).stdout[:16] if ref.exists() else None),
        "gpu": ssh(h, "nvidia-smi --query-gpu=name,driver_version,utilization.gpu,memory.used,memory.total,pstate "
                      "--format=csv,noheader"),
        "gpu_compute_apps": ssh(h, "nvidia-smi --query-compute-apps=process_name,used_memory --format=csv,noheader")
        .splitlines(),
        "units": units,
        "k3s_agent_journal_lines_10min": int(ssh(h, "journalctl -u k3s-agent --since '-10 min' --no-pager | wc -l")
                                             or 0),
        "desktop_gpu": "display on AMD iGPU (drm vendor 0x1002); the RTX 3090 (0x10de) runs only VLLM::EngineCore",
        "mem_kb": {k: int(mem[k]) for k in ("MemTotal", "MemAvailable", "SwapTotal", "SwapFree") if k in mem},
        "loadavg": ssh(h, "cut -d' ' -f1-3 /proc/loadavg"), "nproc": int(ssh(h, "nproc") or 0),
        "ssh_snapshot_transport": {"ok": snap.returncode == 0, "inventory_sha256": sj.get("inventory_sha256"),
                                   "vllm_pids_found": all((sj.get("pids") or {}).values()) if sj else None},
    }
    text = json.dumps(rec, indent=1).replace("0.0.0.0", "<any>")   # bind-all flag; no address is stored
    if IPV4.search(text):
        raise SystemExit("an address leaked into the preflight record")
    OUT.mkdir(parents=True, exist_ok=True)
    f = OUT / f"{rec['utc'][:19].replace(':', '')}_host-preflight-gpu-node-2.json"
    f.write_text(text + "\n")
    rs = rec["running_server"]
    print(f"{f.relative_to(REPO)}: server {rs.get('model')} flags==template {rs.get('flags_equal_g0_template')} "
          f"env==template {rs.get('env_equal_template')}; vllm {ver[0]}; snapshot transport "
          f"{rec['ssh_snapshot_transport']['ok']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
