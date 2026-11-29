#!/usr/bin/env bash
# X2 G0 host hygiene for gpu-node-2 (B-X2-2; docs/X2_G0_READINESS.md). PREPARED, NOT EXECUTED BY CLAUDE.
#
#   ssh tb@10.10.10.2 'bash -s' -- status          < scripts/x2_g0_host_hygiene.sh   # read-only
#   ssh -t tb@10.10.10.2 'bash -s' -- plan         < scripts/x2_g0_host_hygiene.sh   # prints the commands only
#   ssh -t tb@10.10.10.2 'sudo bash -s' -- apply   < scripts/x2_g0_host_hygiene.sh   # OWNER ONLY (sudo)
#   ssh -t tb@10.10.10.2 'sudo bash -s' -- revert  < scripts/x2_g0_host_hygiene.sh   # OWNER ONLY (sudo)
#   add `--gdm` after apply/revert to also stop/start the desktop (optional: it runs on the AMD iGPU, not the 3090)
#
# Reversibility: `apply` uses `systemctl stop` only. It never disables, masks, removes or edits a unit, so the
# enablement state is unchanged: `revert` (systemctl start of the same units) or a reboot restores the host exactly.
# The units active before `apply` are written to /run/x2_g0_hygiene.before (tmpfs; gone after a reboot), and
# `revert` starts only those. vLLM, sshd, NetworkManager, nvidia-persistenced and the wired link are never touched.
set -euo pipefail
UNITS=(k3s-agent.service unattended-upgrades.service
       apt-daily.timer apt-daily-upgrade.timer sysstat-collect.timer fwupd-refresh.timer anacron.timer
       man-db.timer motd-news.timer update-notifier-download.timer dpkg-db-backup.timer logrotate.timer fstrim.timer)
STATE=/run/x2_g0_hygiene.before
mode=${1:-status}; gdm=${2:-}
[ "$gdm" = "--gdm" ] && UNITS+=(gdm.service)

case "$mode" in
  status)
    for u in "${UNITS[@]}" gdm.service; do printf '%s=%s/%s\n' "$u" "$(systemctl is-active "$u" 2>/dev/null)" \
      "$(systemctl is-enabled "$u" 2>/dev/null)"; done
    systemctl list-units --type=service --state=running --no-legend 2>/dev/null | grep -Ei 'apt|dpkg|upgrade' || true
    [ -f "$STATE" ] && echo "applied (state file present): $(tr '\n' ' ' < "$STATE")" || echo "not applied" ;;
  plan)
    for u in "${UNITS[@]}"; do echo "sudo systemctl stop $u    # revert: sudo systemctl start $u"; done ;;
  apply)
    [ "$(id -u)" = 0 ] || { echo "apply needs sudo" >&2; exit 3; }
    if pgrep -x apt-get >/dev/null || pgrep -x dpkg >/dev/null || pgrep -f unattended-upgrade-shutdown >/dev/null; then
      echo "a package operation is running; refusing (wait, then retry)" >&2; exit 4; fi
    : > "$STATE"
    for u in "${UNITS[@]}"; do
      if systemctl is-active --quiet "$u" || [ "$(systemctl is-active "$u" 2>/dev/null)" = activating ]; then
        echo "$u" >> "$STATE"; systemctl stop "$u"; echo "stopped $u"; fi
    done
    echo "state -> $STATE" ;;
  revert)
    [ "$(id -u)" = 0 ] || { echo "revert needs sudo" >&2; exit 3; }
    [ -f "$STATE" ] || { echo "no $STATE (not applied this boot, or rebooted: nothing to revert)"; exit 0; }
    while read -r u; do [ -n "$u" ] && systemctl start "$u" && echo "started $u"; done < "$STATE"
    rm -f "$STATE" ;;
  *) echo "usage: {status|plan|apply|revert} [--gdm]" >&2; exit 2 ;;
esac
