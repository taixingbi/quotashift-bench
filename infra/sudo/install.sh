#!/bin/bash
# Install the QuotaShift least-privilege sudo policy on ONE host. OWNER ONLY, interactive sudo, after approval.
#   scp -r infra/sudo tb@HOST:x2/sudo-staging
#   ssh -t tb@HOST 'sudo bash ~/x2/sudo-staging/install.sh gpu-node-2'     # or gpu-node-1
# Steps (aborts on the first failure, leaving sudoers unchanged):
#   1 copy the staged files into a root-only temp dir (the staging dir is user-writable: never install from it)
#   2 the helpers' SHA-256 must equal the digests inside the policy file; the policy must parse (visudo -cf)
#   3 refuse if /etc/sudoers.d/quotashift-maint exists, or if /etc/sudoers does not include /etc/sudoers.d
#   4 install helpers root:root 0755 to /usr/local/sbin, policy root:root 0440 to /etc/sudoers.d/quotashift-maint
#   5 full visudo -c; on failure remove the new policy file immediately (sudo keeps working on the old policy)
#   6 print sudo -l -U tb
set -euo pipefail
umask 077
export PATH=/usr/sbin:/usr/bin:/sbin:/bin LC_ALL=C
[ "$(id -u)" = 0 ] || { echo "run with sudo" >&2; exit 3; }
host=${1:?host name (gpu-node-1|gpu-node-2)}
[ "$host" = "$(hostname -s)" ] || { echo "this is $(hostname -s), not $host" >&2; exit 3; }
SRC=$(cd "$(dirname "$0")" && pwd)
DST=/etc/sudoers.d/quotashift-maint
[ ! -e "$DST" ] || { echo "$DST exists; run rollback.sh first" >&2; exit 4; }
grep -qE '^[@#]includedir /etc/sudoers.d' /etc/sudoers || { echo "/etc/sudoers does not include /etc/sudoers.d" >&2; exit 4; }
T=$(mktemp -d /root/qs-sudo.XXXXXX); trap 'rm -rf "$T"' EXIT
install -o root -g root -m 0755 "$SRC/qs-inspect" "$T/qs-inspect"
install -o root -g root -m 0440 "$SRC/quotashift-maint.$host.sudoers" "$T/policy"
need=(qs-inspect)
if grep -q 'qs-hygiene' "$T/policy"; then install -o root -g root -m 0755 "$SRC/qs-hygiene" "$T/qs-hygiene"; need+=(qs-hygiene); fi
for f in "${need[@]}"; do
  h=$(sha256sum "$T/$f" | cut -d' ' -f1)
  grep -q "sha256:$h /usr/local/sbin/$f " "$T/policy" || { echo "digest of $f ($h) is not the one pinned in the policy" >&2; exit 5; }
  echo "verified $f sha256 $h"
done
visudo -cf "$T/policy"
for f in "${need[@]}"; do install -o root -g root -m 0755 "$T/$f" "/usr/local/sbin/$f"; done
install -o root -g root -m 0440 "$T/policy" "$DST"
if ! visudo -c >/dev/null; then rm -f "$DST"; echo "full visudo -c failed; policy removed, sudoers unchanged" >&2; exit 6; fi
echo "installed: $(stat -c '%n %U:%G %a' "$DST" ${need[*]/#//usr/local/sbin/})"
sudo -l -U tb
