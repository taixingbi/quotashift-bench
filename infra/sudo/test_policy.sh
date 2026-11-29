#!/bin/bash
# Verify the installed policy as user tb (NO sudo password; every call uses sudo -n). Changes nothing on the host:
# only read-only approved commands are executed; apply/revert are checked by `sudo -n -l` (listing), not run.
#   ssh tb@HOST 'bash -s' < infra/sudo/test_policy.sh
set -uo pipefail
pass=0; fail=0
ok()  { if "$@" >/dev/null 2>&1; then echo "PASS allowed: $*"; pass=$((pass+1)); else echo "FAIL should be allowed: $*"; fail=$((fail+1)); fi; }
no()  { if "$@" >/dev/null 2>&1; then echo "FAIL should be REFUSED: $*"; fail=$((fail+1)); else echo "PASS refused: $*"; pass=$((pass+1)); fi; }
lst() { if sudo -n -l "$@" >/dev/null 2>&1; then echo "PASS listed: $*"; pass=$((pass+1)); else echo "FAIL not listed: $*"; fail=$((fail+1)); fi; }
H=/usr/local/sbin/qs-hygiene; I=/usr/local/sbin/qs-inspect
echo "== sudo -n -l"; sudo -n -l 2>&1 | sed -n '/may run the following/,$p'
for a in units firewall-counts docker-ps sshd-auth disk; do ok sudo -n $I $a; done
if [ -x $H ]; then ok sudo -n $H status; ok sudo -n $H plan; lst $H apply; lst $H revert
  no sudo -n $H; no sudo -n $H status extra; no sudo -n $H apply --gdm; no sudo -n $H stop; fi
no sudo -n true; no sudo -n -s true; no sudo -n -i true; no sudo -n /bin/bash -c true; no sudo -n /bin/sh -c true
no sudo -n systemctl stop ssh; no sudo -n systemctl status ssh; no sudo -n /usr/bin/systemctl --version
no sudo -n rm -f /tmp/qs-nonexistent; no sudo -n tee /tmp/qs-x; no sudo -n -e /etc/hosts; no sudoedit -n /etc/hosts
no sudo -n $I; no sudo -n $I units extra; no sudo -n $I ../../bin/sh; no sudo -n "$I units"
no sudo -n -u nobody $I units; no sudo -n -E $I units; no sudo -n FOO=1 $I units; no sudo -n env $I units
no sudo -n /usr/bin/k3s --version
# `sudo -n -l /bin/bash` only QUERIES the policy; tb's existing password rule (ALL) makes it succeed without running
# anything. What matters is that no shell runs WITHOUT a password, which the bash/sh/-s/-i refusals above check.
nopw_lines=$(sudo -n -l 2>/dev/null | grep -A100 'may run the following' | tr -s ' \n' ' ' | grep -o 'NOPASSWD:[^()]*' || true)
if echo "$nopw_lines" | grep -Eq '(^|[ ,:])(ALL|/bin/(ba)?sh|/usr/bin/(ba)?sh|/usr/bin/systemctl|/bin/rm|/usr/bin/rm)([ ,]|$)'; then
  echo "FAIL NOPASSWD grants a shell, systemctl, rm or ALL"; fail=$((fail+1)); else echo "PASS NOPASSWD lists only qs-* helpers"; pass=$((pass+1)); fi
echo "== result: $pass passed, $fail failed"; [ $fail = 0 ]
