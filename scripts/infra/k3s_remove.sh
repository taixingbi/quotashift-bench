#!/usr/bin/env bash
# Remove a K3s AGENT installation completely (owner decision 2026-11-29). Run by the OWNER with sudo, one host at a
# time. Audit and rationale: docs/INFRA_K3S_REMOVAL.md.
#
#   scp scripts/infra/k3s_remove.sh tb@HOST:x2/           (done by Claude; hash printed in the audit)
#   ssh -t tb@HOST 'sudo bash ~/x2/k3s_remove.sh inspect'   # read-only; writes ~tb/x2/k3s_<host>_inspect.log
#   ssh -t tb@HOST 'sudo bash ~/x2/k3s_remove.sh remove'    # uninstall; writes ~tb/x2/k3s_<host>_remove.log
#   ssh -t tb@HOST 'sudo bash ~/x2/k3s_remove.sh remove --delete-storage-pvc <pvc-dir-name>'
#       ONLY with explicit owner authorization to delete that local-path volume (2026-11-29: gpu-node-1 Prometheus PVC).
#       Extra guards: the storage dir holds exactly that one entry; the name is a local-path PVC dir; nothing is
#       mounted under it; no process has a file or cwd under it; no k3s containerd-shim runs. Then that one directory
#       is deleted (one file system), followed by the unchanged remove flow; every other guard stays active.
#
# remove, in order (aborts on the first failed guard; nothing is deleted before the guards pass):
#   guards  agent install only (no k3s server unit), official script hash as audited, no k3s server reachable is NOT
#           required (owner decision), local-path storage EMPTY (else refuse and list it), no k3s mounts in use
#   1  k3s-containerd-compat.service (non-standard, gpu-node-2 only): disable, remove the unit file. Required, or the
#      official uninstall stops early ("Additional k3s services installed") and leaves binaries and data behind
#   2  /usr/local/bin/k3s-agent-uninstall.sh (official; it runs k3s-killall.sh)
#   3  k3s-only leftovers the official script does not remove: /etc/rancher/node (node password) and, if every entry
#      is a kubelet pod-log symlink, /var/log/containers and /var/log/pods. Empty /etc/rancher, /etc/cni removed only
#      if empty
# Never touched: docker, containerd (/etc/containerd, /var/lib/containerd, /run/containerd), NVIDIA driver and
# toolkit (/usr/local/nvidia, /etc/nvidia-container-runtime), tailscale, NetworkManager, ssh, vLLM, model caches.
# No secret is printed: the agent env file is reported as key names only.
set -euo pipefail
mode=${1:-inspect}
ALLOW_PVC=""
if [ "${2:-}" = "--delete-storage-pvc" ]; then ALLOW_PVC=${3:?pvc dir name required}; fi
[ "$(id -u)" = 0 ] || { echo "run with sudo" >&2; exit 3; }
H=$(hostname -s)
OUTDIR=$(getent passwd "${SUDO_USER:-tb}" | cut -d: -f6)/x2
mkdir -p "$OUTDIR"
LOG="$OUTDIR/k3s_${H}_${mode}${ALLOW_PVC:+_with_pvc_delete}_$(date -u +%Y%m%dT%H%M%SZ).log"
exec > >(tee "$LOG") 2>&1
UNINSTALL=/usr/local/bin/k3s-agent-uninstall.sh
KILLALL=/usr/local/bin/k3s-killall.sh
UNINSTALL_SHA=577867e703418433   # first 16 hex of sha256, audited 2026-11-29 on both hosts
KILLALL_SHA=6990bdded9a67693
STORAGE=/var/lib/rancher/k3s/storage
echo "# k3s_remove $mode on $H at $(date -u +%FT%TZ)"

ipt_counts() {
  for t in iptables ip6tables; do
    all=$($t-save 2>/dev/null | grep -c '^-A' || true)
    k=$($t-save 2>/dev/null | grep '^-A' | grep -cE 'KUBE-|CNI-|[Ff][Ll][Aa][Nn][Nn][Ee][Ll]' || true)
    echo "$t rules total=$all k3s_related=$k"
  done
}

inspect() {
  echo "## units"; systemctl list-unit-files --no-legend | grep -Ei '^k3s' || true
  for u in k3s k3s-agent k3s-containerd-compat; do echo "$u=$(systemctl is-active $u 2>/dev/null)/$(systemctl is-enabled $u 2>/dev/null)"; done
  echo "## agent env file (key names only)"; [ -f /etc/systemd/system/k3s-agent.service.env ] && cut -d= -f1 /etc/systemd/system/k3s-agent.service.env | sed 's/^/  /'
  echo "## official scripts"; for f in $UNINSTALL $KILLALL; do [ -f $f ] && echo "$(sha256sum $f | cut -c1-16) $f"; done
  echo "## data"; du -sh /var/lib/rancher/k3s/* /var/lib/kubelet /etc/rancher/* /var/log/pods /var/log/containers 2>/dev/null || true
  echo "## local-path storage ($STORAGE)"
  if [ -d $STORAGE ]; then
    echo "entries: $(find $STORAGE -mindepth 1 | wc -l); files: $(find $STORAGE -type f | wc -l); size: $(du -sh $STORAGE | cut -f1)"
    find $STORAGE -mindepth 1 -maxdepth 2 -printf '  %M %u %s %TY-%Tm-%Td %p\n' | head -50 || true
  else echo "absent"; fi
  echo "## k3s containerd images/containers (counts only)"; du -sh /var/lib/rancher/k3s/agent/containerd 2>/dev/null || true
  echo "## mounts"; grep -E ' /(run/k3s|var/lib/kubelet|var/lib/rancher|run/netns/cni-)' /proc/mounts | awk '{print $2}' || true
  echo "## /var/log/containers entries that are NOT symlinks into /var/log/pods"
  find /var/log/containers -mindepth 1 \( ! -type l -o ! -lname '/var/log/pods/*' \) -printf '  %p\n' 2>/dev/null || true
  echo "## /var/log/pods namespaces"; ls /var/log/pods 2>/dev/null | cut -d_ -f1 | sort | uniq -c || true
  echo "## iptables"; ipt_counts
  echo "## docker containers (names/state only)"; docker ps -a --format '  {{.Names}} {{.State}}' 2>/dev/null | head -20 || true
  echo "## system containerd namespaces"; ctr_bin=/usr/bin/ctr; [ -x $ctr_bin ] && $ctr_bin -a /run/containerd/containerd.sock namespaces ls 2>/dev/null || true
}

k3s_shims() { ps -e -o pid= -o args= | grep -E '/var/lib/rancher/k3s/data/[^/]+/bin/containerd-shim' | grep -v grep || true; }

pvc_guard() {
  local f=0 entries
  entries=$(find $STORAGE -mindepth 1 -maxdepth 1 -printf '%f\n')
  [ "$entries" = "$ALLOW_PVC" ] || { echo "GUARD(pvc): storage entries are not exactly '$ALLOW_PVC': $entries"; f=1; }
  echo "$ALLOW_PVC" | grep -Eq '^pvc-[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}_[a-z0-9-]+_[a-z0-9-]+$' \
    || { echo "GUARD(pvc): '$ALLOW_PVC' is not a local-path PVC directory name"; f=1; }
  [ -d "$STORAGE/$ALLOW_PVC" ] && [ ! -L "$STORAGE/$ALLOW_PVC" ] || { echo "GUARD(pvc): not a real directory"; f=1; }
  grep -q " $STORAGE" /proc/mounts && { echo "GUARD(pvc): something is mounted under $STORAGE"; f=1; }
  local users; users=$(find /proc/[0-9]*/fd /proc/[0-9]*/cwd -maxdepth 1 -lname "$STORAGE/*" -printf '%h\n' 2>/dev/null | cut -d/ -f3 | sort -u | tr '\n' ' ' || true)
  [ -z "$users" ] || { echo "GUARD(pvc): processes use files under storage: pids $users"; f=1; }
  [ -z "$(k3s_shims)" ] || { echo "GUARD(pvc): k3s containerd-shim processes running"; f=1; }
  [ $f = 0 ] && echo "pvc guard passed: $ALLOW_PVC ($(find "$STORAGE/$ALLOW_PVC" -type f | wc -l) files, $(du -sh "$STORAGE/$ALLOW_PVC" | cut -f1))"
  return $f
}

guards() {
  local fail=0
  [ -f /etc/systemd/system/k3s.service ] && { echo "GUARD: k3s SERVER unit present; this script handles agents only"; fail=1; }
  [ -x $UNINSTALL ] || { echo "GUARD: $UNINSTALL missing"; fail=1; }
  [ "$(sha256sum $UNINSTALL | cut -c1-16)" = $UNINSTALL_SHA ] || { echo "GUARD: uninstall script differs from the audited one"; fail=1; }
  [ "$(sha256sum $KILLALL | cut -c1-16)" = $KILLALL_SHA ] || { echo "GUARD: killall script differs from the audited one"; fail=1; }
  if [ -d $STORAGE ] && [ -n "$(find $STORAGE -mindepth 1 -type f -print -quit)" ]; then
    if [ -n "$ALLOW_PVC" ]; then
      pvc_guard || fail=1
    else
      echo "GUARD: local-path storage holds files; REFUSING (owner must decide):"
      find $STORAGE -type f -printf '  %s %p\n' | head -50 || true; fail=1
    fi
  fi
  grep -qE ' /var/lib/kubelet/pods/' /proc/mounts && { echo "GUARD: kubelet pod volumes are mounted (live pods?)"; fail=1; }
  [ $fail = 0 ] || { echo "ABORTED before any change"; exit 4; }
  echo "guards passed"
}

remove() {
  inspect
  guards
  echo "## before"; ipt_counts
  if [ -n "$ALLOW_PVC" ] && [ -d "$STORAGE/$ALLOW_PVC" ]; then
    echo "## 0 owner-authorized deletion of local-path volume $ALLOW_PVC"
    rm -r --one-file-system -- "${STORAGE:?}/$ALLOW_PVC"
    rmdir "$STORAGE"
    [ ! -e "$STORAGE" ] && echo "deleted $STORAGE"
  fi
  if [ -f /etc/systemd/system/k3s-containerd-compat.service ]; then
    echo "## 1 compat unit"
    mountpoint -q /run/containerd && { echo "/run/containerd is a mountpoint (compat bind active); refusing"; exit 5; }
    systemctl disable k3s-containerd-compat.service || true
    systemctl reset-failed k3s-containerd-compat.service 2>/dev/null || true
    rm -f /etc/systemd/system/k3s-containerd-compat.service
    systemctl daemon-reload
  fi
  echo "## 2 official uninstall"
  $UNINSTALL
  echo "## 3 k3s-only leftovers"
  rm -f /etc/rancher/node/password; rmdir /etc/rancher/node 2>/dev/null || true; rmdir /etc/rancher 2>/dev/null || true
  if [ -d /var/log/containers ] && [ -z "$(find /var/log/containers -mindepth 1 \( ! -type l -o ! -lname '/var/log/pods/*' \) -print -quit)" ]; then
    find /var/log/containers -mindepth 1 -type l -lname '/var/log/pods/*' -delete; rmdir /var/log/containers
    [ -d /var/log/pods ] && rm -r --one-file-system /var/log/pods
  else echo "kept /var/log/containers (non-kubelet entries present)"; fi
  rmdir /etc/cni/net.d 2>/dev/null || true; rmdir /etc/cni 2>/dev/null || true; rmdir /var/lib/rancher 2>/dev/null || true
  systemctl daemon-reload
  echo "## after"; ipt_counts
  echo "## remaining"; ls -d /usr/local/bin/k3s* /usr/local/bin/kubectl /usr/local/bin/crictl /var/lib/rancher /var/lib/kubelet /etc/rancher /run/k3s /run/flannel /var/lib/cni /var/log/pods /var/log/containers /etc/systemd/system/k3s* 2>/dev/null || echo "none of the k3s paths remain"
  ls -la /usr/local/bin/ctr 2>/dev/null || true
  echo "# done $(date -u +%FT%TZ)"
}

case "$mode" in inspect) inspect ;; remove) remove ;; *) echo "usage: inspect|remove" >&2; exit 2 ;; esac
