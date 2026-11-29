# Least-privilege passwordless sudo for the GPU hosts: PROPOSAL (not installed)

**Status: INSTALLED on both hosts, 2026-11-29**, by the owner with interactive sudo, after approval.
- **gpu-node-2** (15:10 EST): inspect and hygiene. `test_policy.sh`: **35 passed, 0 failed**.
- **gpu-node-1** (15:13 EST): inspect only, no hygiene helper. `test_policy.sh`: **27 passed, 0 failed**.
- Results are in `reports/infra/sudo/`. `sudo -l -U tb` shows exactly the pinned lines plus tb's pre-existing
  password rule.
- **Test fix after the first run:** `sudo -n -l /bin/bash` *queries* the policy and succeeds through tb's existing
  password rule without running anything. It is replaced by a check that the NOPASSWD entries grant no shell,
  systemctl, rm or ALL.
- **Findings from `qs-inspect sshd-auth`:** both hosts have `passwordauthentication yes` and
  `permitrootlogin without-password`. Disabling SSH password login is recommended; it has not been changed.

**Files** (`infra/sudo/`):

| File | Purpose | SHA-256 |
|---|---|---|
| `qs-hygiene` | root helper: X2 G0 host hygiene, fixed unit list | `49ade4aee3d244fa…1881b2a9` |
| `qs-inspect` | root helper: read-only inspections | `2cb36602e6c10767…f4117eebc` |
| `quotashift-maint.gpu-node-2.sudoers` | policy for gpu-node-2: inspect plus hygiene | pins both digests |
| `quotashift-maint.gpu-node-1.sudoers` | policy for gpu-node-1: inspect only (outside X2) | pins the inspect digest |
| `install.sh` / `test_policy.sh` / `rollback.sh` | install (owner), verify (as tb, no password), remove (owner) | — |

## 1. Audit (read-only, 2026-11-29 15:05 EST)

- **SSH:** key-based login (`BatchMode`, no password) works for `tb@10.10.10.1` and `tb@10.10.10.2`.
- **sudo:** 1.9.15p5. `tb` is in the `sudo` group, so it has full sudo **with a password**; `sudo -n true` refuses.
  `/etc/sudoers.d` holds only `README`.
- **Permissions:** `/`, `/usr`, `/usr/local`, `/usr/local/sbin` and `/etc/sudoers.d` are root:root 0755.

**Already works without sudo (no policy needed):**
- SSH and all research work as `tb`: the conda envs, starting and stopping our own `vllm serve` (`x1_g0_server.sh`),
  `nvidia-smi` queries, the HF cache (writable), `systemctl is-active` and `status`, and `journalctl` for all units
  (`tb` is in `adm`).
- The X2 snapshot over SSH (`x2_host_snapshot.py`), `ip`, `ss`, `/proc` for our own processes, and the readiness and
  preflight scripts.

**Needs root today:**
- stopping or starting system units: polkit asks for "interactive authentication";
- `iptables-save`;
- `docker` (the socket is root-only; `tb` is not in `docker`, and should not be, because membership is
  root-equivalent);
- `sshd -T`;
- reading root-owned directories.

**Disclosure.** During this audit I ran `systemctl stop motd-news.timer` as `tb` on each host to show the refusal.
Polkit refused it and nothing changed, but it should not have been run.

## 2. Proposed policy (exact text for gpu-node-2; gpu-node-1 omits the `QS_HYGIENE` block)

```
Cmnd_Alias QS_INSPECT = \
    sha256:2cb36602e6c107671584942cead988c0eaddc119fff264a64a52147f4117eebc /usr/local/sbin/qs-inspect units, \
    sha256:2cb36602…f4117eebc /usr/local/sbin/qs-inspect firewall-counts, \
    sha256:2cb36602…f4117eebc /usr/local/sbin/qs-inspect docker-ps, \
    sha256:2cb36602…f4117eebc /usr/local/sbin/qs-inspect sshd-auth, \
    sha256:2cb36602…f4117eebc /usr/local/sbin/qs-inspect disk

Cmnd_Alias QS_HYGIENE = \
    sha256:49ade4aee3d244fa6f4e7880cf8b659a5bdaa6a3d56198e119cf69bf1881b2a9 /usr/local/sbin/qs-hygiene status, \
    sha256:49ade4ae…1881b2a9 /usr/local/sbin/qs-hygiene plan, \
    sha256:49ade4ae…1881b2a9 /usr/local/sbin/qs-hygiene apply, \
    sha256:49ade4ae…1881b2a9 /usr/local/sbin/qs-hygiene revert

Defaults!QS_INSPECT, QS_HYGIENE env_reset, !setenv
tb ALL=(root) NOPASSWD: QS_INSPECT, QS_HYGIENE
```

Full-length digests are in `infra/sudo/quotashift-maint.*.sudoers`. Both files pass `visudo -cf` on their hosts: run as
`tb` on a copy in `/tmp`, deleted afterwards.

**What each approved command does:**

| Command | Effect | Why |
|---|---|---|
| `qs-hygiene status` / `plan` | read-only: unit states, and what `apply` would stop | X2 B-X2-2 |
| `qs-hygiene apply` | `systemctl stop` of 12 **fixed** units for the current boot: unattended-upgrades and the apt-daily, apt-daily-upgrade, sysstat-collect, fwupd-refresh, anacron, man-db, motd-news, update-notifier-download, dpkg-db-backup, logrotate and fstrim timers. Only those that are active; refuses during a package operation or if already applied. State goes to `/run/quotashift` (root 0700, tmpfs) | quiet host during G0 stages |
| `qs-hygiene revert` | `systemctl start` of exactly the units `apply` stopped, each checked against the fixed list | restore after G0 |
| `qs-inspect units` | `is-active` / `is-enabled` of ssh, NetworkManager, docker, containerd, nvidia-persistenced, tailscaled, gdm and the apt units; k3s unit-file count | host health |
| `qs-inspect firewall-counts` | iptables and ip6tables **rule counts** (total, docker, tailscale, kube/cni/flannel). Never the rules themselves | network audit |
| `qs-inspect docker-ps` | container names, states and images | runtime audit |
| `qs-inspect sshd-auth` | effective `pubkeyauthentication`, `passwordauthentication`, `kbdinteractiveauthentication`, `permitrootlogin`, `authenticationmethods` | SSH hardening check |
| `qs-inspect disk` | `df /`; `du` of `/var/lib/docker`, `/var/lib/containerd`, `/var/log` | capacity |

**Not included, by design:**
- gdm (the owner keeps it running);
- reboot and shutdown;
- package installs and upgrades;
- any change to network, firewall, ssh or NVIDIA (clocks, persistence, power limits are serving-config variables
  for X2);
- docker control;
- vLLM, which needs no root;
- file deletion;
- **K3s**: already removed as a separate, explicitly approved one-time operation (`docs/INFRA_K3S_REMOVAL.md`). The
  policy grants nothing for it.

## 3. Security review

| Requirement | How it is met |
|---|---|
| No arbitrary shell, no `NOPASSWD: ALL` | 9 (node-2) or 5 (node-1) exact command lines. No wildcard, no shell, no `sudoedit`, no `SETENV`; run-as `root` only. Every other sudo use still needs tb's password |
| Fixed arguments | sudoers matches the **exact** argument; `qs-* ` with no argument, extra arguments or other words is refused by sudo, before the helper runs. The helpers also require `$# = 1` and use a `case` over fixed words |
| Root-owned, not user-writable | helpers are root:root 0755 in `/usr/local/sbin`; the parent chain is root 0755 (checked). The policy is root:root 0440 |
| Tamper resistance | **digest pinning**: sudo hashes the helper on every call and refuses if it differs from the policy |
| Environment | `env_reset` and `!setenv`. The helpers set `PATH`, `LC_ALL` and `umask` themselves, read no user files and source nothing |
| No user-controlled write targets | the helpers write only `/run/quotashift` and `/var/log/quotashift`, both root 0700, created by root. Nothing in `~tb`, so no symlink attack. (The completed one-time `k3s_remove.sh` did write logs into `~tb/x2` as root; it is not in this policy, and its staged copies can be deleted by tb) |
| Unrestricted systemctl | not granted. Only the helper calls `systemctl`, and only stop or start of the 12 fixed units |
| File deletion | not granted. The helpers delete only their own `/run` state file |
| SSH, networking, NVIDIA, Docker, vLLM | none of their units or files is in any helper; `qs-inspect` is read-only |
| Auditing | sudo logs every call to `/var/log/auth.log`; `qs-hygiene` also logs apply and revert to `/var/log/quotashift/qs.log` |

**Residual risk.** Anyone who controls tb's SSH key, or a process running as tb, could:
- stop the 12 maintenance units, which delays security updates until `revert` or a reboot;
- read container names, firewall rule counts and sshd auth settings.

They could not gain a root shell, change files, or alter networking, the GPU or SSH.

**Mitigations:**
- `qs-hygiene status` shows the applied state.
- Apply hygiene only for the length of a G0 campaign, then `revert`.
- A reboot always restores.
- gpu-node-1 gets no hygiene at all.

## 4. Installation procedure (owner, once per host, after approval; about 3 min per host)

```sh
# from the repo on the Mac; staging is user-writable, so install.sh copies into a root-only dir before checking
scp -r infra/sudo tb@10.10.10.2:x2/sudo-staging
ssh -t tb@10.10.10.2 'sudo bash ~/x2/sudo-staging/install.sh gpu-node-2'
ssh tb@10.10.10.2 'bash -s' < infra/sudo/test_policy.sh           # as tb, no password: must end "0 failed"
# then the same for gpu-node-1 with install.sh gpu-node-1
```

`install.sh` aborts with sudoers unchanged in any of these cases:
- the host name differs;
- the policy file already exists;
- `/etc/sudoers` does not include `/etc/sudoers.d`;
- a helper digest differs from the policy;
- `visudo -cf` fails.

After installing, it runs a full `visudo -c`. If that fails, it removes the new file at once. It finishes with
`sudo -l -U tb`.

**Recommended:** keep a second SSH session with a working `sudo -v` open until `test_policy.sh` passes.

## 5. Verification plan (`infra/sudo/test_policy.sh`, as tb, `sudo -n` only, read-only)

**Allowed, executed:**
- `qs-inspect units`, `firewall-counts`, `docker-ps`, `sshd-auth`, `disk`;
- `qs-hygiene status`, `plan`.

**Allowed, listed only (`sudo -n -l`), not executed:** `qs-hygiene apply` and `revert`. They are run only when hygiene
is actually wanted. Hygiene for gpu-node-2 is already approved for g0m0.

**Must be refused:**
- `sudo -n true`, `-s`, `-i`, `/bin/bash -c`, `/bin/sh -c`;
- `systemctl stop ssh`, `systemctl status ssh`, `systemctl --version`;
- `rm`, `tee`, `sudo -e`, `sudoedit`;
- `qs-inspect` with no argument, an extra argument, a path-traversal argument, or a quoted single word;
- `-u nobody`, `-E`, `FOO=1 …`, `env …`, `k3s`, and `-l /bin/bash`;
- on node-2: `qs-hygiene` with no argument, `status extra`, `apply --gdm`, `stop`.

**Pre-install baseline (gpu-node-2, 2026-11-29 15:09):** all 22 refusals PASS. The 5 approved inspections FAIL, as
expected, because nothing is installed. After installation the expected result is **0 failed**.

## 6. Rollback (owner, about 1 min per host)

```sh
ssh -t tb@10.10.10.2 'sudo bash ~/x2/sudo-staging/rollback.sh'
# manual equivalent:
#   sudo /usr/local/sbin/qs-hygiene revert          # only if hygiene is applied this boot
#   sudo rm -f /etc/sudoers.d/quotashift-maint && sudo visudo -c
#   sudo rm -f /usr/local/sbin/qs-hygiene /usr/local/sbin/qs-inspect
```

Rollback restores the exact pre-install sudo state. `/var/log/quotashift` is kept as the audit trail.

## 7. Effect on the X2 G0 campaign

- With the policy on gpu-node-2, `sudo -n qs-hygiene apply` and `revert` run without the owner. They replace
  `scripts/x2_g0_host_hygiene.sh`, with the same unit list minus `k3s-agent`, which has been removed.
- The live drivers' interactive **TTY "yes"** gate is a frozen protocol control, not a sudo matter. It is unchanged:
  qualification, the calA stage and the main stage still need the owner at a terminal.
