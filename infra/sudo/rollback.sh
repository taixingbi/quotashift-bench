#!/bin/bash
# Remove the QuotaShift sudo policy from ONE host. OWNER, interactive sudo. Restores the pre-install state exactly.
#   ssh -t tb@HOST 'sudo bash ~/x2/sudo-staging/rollback.sh'
# Manual equivalent:  sudo /usr/local/sbin/qs-hygiene revert   (only if applied this boot)
#                     sudo rm -f /etc/sudoers.d/quotashift-maint && sudo visudo -c
#                     sudo rm -f /usr/local/sbin/qs-hygiene /usr/local/sbin/qs-inspect
set -euo pipefail
export PATH=/usr/sbin:/usr/bin:/sbin:/bin LC_ALL=C
[ "$(id -u)" = 0 ] || { echo "run with sudo" >&2; exit 3; }
if [ -x /usr/local/sbin/qs-hygiene ] && [ -f /run/quotashift/hygiene.before ]; then /usr/local/sbin/qs-hygiene revert; fi
rm -f /etc/sudoers.d/quotashift-maint
visudo -c >/dev/null && echo "sudoers OK without quotashift-maint"
rm -f /usr/local/sbin/qs-hygiene /usr/local/sbin/qs-inspect
rmdir /run/quotashift 2>/dev/null || true
echo "kept /var/log/quotashift (audit log); remove with: sudo rm -r /var/log/quotashift"
sudo -l -U tb | sed -n '/may run the following/,$p'
