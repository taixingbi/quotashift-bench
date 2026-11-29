# K3s removal from gpu-node-1 and gpu-node-2 (infrastructure audit)

**Owner decision (2026-11-29):** remove K3s permanently from both GPU hosts.
- This is infrastructure cleanup, not part of the X2 protocol. It changes no frozen artifact.
- It runs before g0m0 qualification, so the G0 host baseline (snapshot inventory, readiness) is taken after removal.

**Status:** Phase 1 audit complete, read-only, 2026-11-29 14:36–14:45 EST. Phase 2 needs the owner's sudo
(`scripts/infra/k3s_remove.sh`).

## Phase 1: safety audit (read-only, no sudo)

| Item | gpu-node-1 | gpu-node-2 |
|---|---|---|
| Role | **agent** (`k3s-agent.service`, enabled, `activating`); no `k3s.service` | **agent** (same) |
| Installed | 2026-03-23 | 2026-03-18/26 |
| Extra units | — | **`k3s-containerd-compat.service`** (custom, 2026-03-19): bind-mounts `/run/k3s/containerd` onto `/run/containerd` "for GPU Operator compatibility". `failed`, not mounted (`/run/containerd` is not a mountpoint) |
| Process | `k3s agent` only. No containerd-shim, kubelet or flannel processes | same |
| Cluster | the agent fails every ~8 s: "Failed to validate connection to cluster … failed to get CA certs". The server host (`server-node-1`) is **down**: no ICMP; ports 22, 6443 and 6444 closed | same server, same failure |
| Past workloads (pod-log names only) | argocd, alloy (monitoring), gpu-operator DaemonSets | `ai-prod` redis, alloy, gpu-operator DaemonSets |
| Data dirs | `/var/lib/rancher` 233 M (`k3s/{agent,data,storage}`), `/etc/rancher/node` (node password, 33 B), `/var/lib/kubelet` 4 K, `/var/lib/cni` 4 K, `/var/log/pods`, `/var/log/containers` (35 symlinks) | `/var/lib/rancher` 233 M (`k3s/{agent,data}`, **no storage**), `/etc/rancher/node`, `/var/lib/kubelet` 4 K, `/var/lib/cni` 4 K, `/etc/cni/net.d` (empty), pod logs (32 symlinks) |
| Persistent data | **`k3s/storage` exists** (root 0700, 2026-04-09): local-path PV directory. Contents can only be read with sudo, so the removal script **refuses if it holds any file** | none on this host. `/var/lib/kubelet` is 4 K, so the redis pod left no emptyDir data here |
| Mounts | none (k3s, kubelet, CNI netns) | none |
| Network | no cni0/flannel/veth interfaces; no 10.42/10.43 routes. Unrelated: `tailscale0` (advertises **no routes**), `fly`, `docker0` | none. Unrelated: `docker0`, two docker bridges |
| Binaries | `k3s`; symlinks `kubectl`, `crictl` | `k3s`; symlinks `kubectl`, `crictl`, **`ctr`** (→ k3s) |
| Startup config | no k3s sysctl, modules-load, cron, profile or kubeconfig entries; no `/etc/rancher/k3s` | same |

**Independence of everything that must keep working:**
- **NVIDIA driver:** host apt packages. gpu-node-1 has `nvidia-driver-595-open` 595.71.05; gpu-node-2 has
  `nvidia-driver-595` 595.99.02. Both have `nvidia-container-toolkit` 1.19.0 from apt.
- **vLLM:** a plain conda process on each host. Its model caches are in `~/.cache/huggingface`.
- **Docker and containerd:** system packages, using `/run/containerd`, `/var/lib/containerd` and `/etc/containerd`.
- **Network:** NetworkManager, the wired `enp*` links, Wi-Fi and tailscale do not depend on k3s.

**Left alone (shared or not K3s-owned):**
- `/etc/containerd/config.toml`: its `default_runtime_name = "nvidia"` came from the GPU Operator toolkit, but the
  system containerd uses it.
- `/usr/local/nvidia`: the GPU Operator toolkit install.
- `/etc/docker/daemon.json`: the nvidia runtime entry.
- `/etc/nvidia-container-runtime`.
- `/usr/bin/ctr` (containerd's own).
- Docker data.

**Official uninstall script, inspected.**
- `k3s-agent-uninstall.sh` (sha256 `577867e7…`) and `k3s-killall.sh` (`6990bdde…`) are identical on both hosts.
- killall:
  - stops `/etc/systemd/system/k3s*.service`;
  - kills only k3s `containerd-shim` trees under `/var/lib/rancher/k3s/data`;
  - unmounts `/run/k3s` and kubelet volumes;
  - deletes cni and flannel interfaces;
  - runs `tailscale set --advertise-routes=`, a no-op here because no routes are advertised;
  - removes `/var/lib/cni`;
  - rewrites iptables without the `KUBE-`, `CNI-` and flannel rules (docker and tailscale chains are kept).
- uninstall:
  - removes the agent unit and env file;
  - removes the `kubectl`, `crictl` and `ctr` symlinks (only if they are symlinks);
  - removes `/etc/rancher/k3s`, `/run/k3s`, `/run/flannel`, `/var/lib/rancher/k3s`, `/var/lib/kubelet`, and the k3s
    binary and scripts.
- **Problem found on gpu-node-2.** The uninstall **exits early** ("Additional k3s services installed") while any
  `/etc/systemd/system/k3s*.service` remains, and `k3s-containerd-compat.service` matches. Run as-is, it would remove
  only the agent unit and leave the binary and data. The compat unit must be removed first.
- **Not removed by the official script:** `/etc/rancher/node`, `/var/log/pods` and `/var/log/containers`. They are
  K3s/kubelet-only and are removed by step 3 of the removal script.

## Phase 2 procedure (`scripts/infra/k3s_remove.sh`, sha256 `26dcca42…`, copied to `~/x2/` on both hosts)

- **`inspect`** is read-only. It lists `k3s/storage`, the env-file **key names**, mounts, iptables rule counts and
  pod-log namespaces.
- **`remove`** runs `inspect` and then its guards. It aborts before any change if:
  - a server unit is present;
  - either official script differs from the audited hash;
  - **local-path storage holds any file**;
  - kubelet volumes are mounted.

  If the guards pass, it:
  1. disables the compat unit and removes its file (gpu-node-2 only);
  2. runs the official `k3s-agent-uninstall.sh`;
  3. removes the k3s-only leftovers: `/etc/rancher/node`, and pod-log symlinks plus `/var/log/pods` only if every
     entry is a kubelet symlink. Empty `/etc/cni`, `/etc/rancher` and `/var/lib/rancher` are removed with `rmdir`.

  It records iptables rule counts before and after.
- Logs go to `~tb/x2/k3s_<host>_{inspect,remove}.log`, with no secrets.

The owner runs it sequentially, gpu-node-2 then gpu-node-1. Claude verifies each host before the next.
