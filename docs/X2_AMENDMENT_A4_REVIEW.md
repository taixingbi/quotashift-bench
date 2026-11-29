# X2 Amendment A4 review package: G0 wired transport (DRAFT)

**Prepared:** 2026-11-29, 13:18–14:20 EST. Offline work plus read-only host checks.
- No GPU experiment, vLLM restart, host service change, AWS action or cross-platform statistic.
- **A4 is not frozen.** Until it is, every G0 target load is refused.

Amendment text: `docs/PROTOCOL_X2_AMENDMENT_A4.md`. Decision: ADR-X2-A4 in `docs/DECISIONS.md`.

## 1. Proposed amendment and exact changed-file list

**A4 surface**, pinned by the A4 freeze. Candidate hashes are in `reports/x2_a4/A4_CANDIDATE_SHA256.json` (non-binding).

| File | Change | Candidate SHA-256 (16) |
|---|---|---|
| `docs/PROTOCOL_X2_AMENDMENT_A4.md` | new: the amendment | `4b18a9db4174bbf7` |
| `src/quotashift/x2/transport_a4.py` | new: overlay and fail-closed rules | `fb06ed0d24e2aba9` |
| `src/quotashift/targets.py` | +3 lines in `load_target` (hook); not pinned by any earlier manifest | `e9865ccb3754457a` |
| `scripts/pin_x2_a4.py` | new: `--candidate` / `--write` (`x2_amend_a4`, write-once) / `--check` | `f4ce7f9ccc04bbb7` |
| `scripts/x2_a4_validate.py` | new: offline matrix, `--preflight`, `--audit-results` | `a4d2a88a851eb61e` |

**Non-pinned support:**
- `tests/unit/test_x2_a4.py`, new: 26 tests.
- `scripts/x2_network_readiness.py`:
  - `/health` is measured on the A4 effective URL; `--http-url frozen` keeps the old behaviour;
  - adds `http_path` evidence and records which URL kind was measured.
- `scripts/x2_g0_host_preflight.py`, new: read-only host record.
- `scripts/x2_g0_host_hygiene.sh`, new: prepared, not executed.
- `docs/X2_G0_RUNBOOK.md`: A4 env on every G0 command, wired `$G0_SSH`, A4 preflight and audit, hygiene script.
- `docs/X2_G0_READINESS.md`, `docs/DECISIONS.md`, `docs/KNOWN_LIMITATIONS.md`, `IMPLEMENTATION_STATUS.md`.
- `reports/x2/readiness/`: two new records, `INDEX.md`, `SHA256SUMS`.
- `reports/x2_a4/`: validation JSON and log, candidate manifest.

**The overlay** applies only to targets whose file bytes equal the X2 Freeze 1 pin:

| Target | Field | Frozen | Effective under X2-A4 |
|---|---|---|---|
| `x2-g0-qwen` (`e20f5e4d…`) | `backend_url` | `http://192.168.86.176:8000` (Wi-Fi) | `http://10.10.10.2:8000` (wired) |
| `x2-g0-mistral` (`0cbb88dc…`) | `backend_url` | `http://192.168.86.176:8000` (Wi-Fi) | `http://10.10.10.2:8000` (wired) |

Every other field and every other target is unchanged (validated).

## 2. Frozen-artifact preservation evidence

- `pin_v5`, `pin_x2`, `pin_x2_a2`, `pin_x2_a3` and `pin_x1 --check` all pass, before and after the change
  (validation section `pins`).
- **Frozen-diff.** The union of all seven earlier manifests (v5 ×2, X1, A1, X2 Freeze 1, A2, A3) holds 141 pinned
  paths, the manifests included. The intersection with every file changed or added since `f73b48e` (23 files) is
  **empty**.
- Both G0 target files still hash to their X2 Freeze 1 pins, and A4's `SCOPE` constants equal those pins (test and
  validation).
- The A4 manifest records the SHA-256 of all six earlier manifests. `--write` and `--check` require
  `pin_v5.check()` and `pin_x2_a3.check()`; the A3 check re-verifies A2, X2 Freeze 1, X1 and A1.
- `experiments/x2_a4/` does not exist. Validation uses a temporary manifest only.

## 3. Wired transport verification

### 3.1 Effective identity on every execution path

Offline validation (`reports/x2_a4/A4_OFFLINE_VALIDATION.json`): **53/54 pass, 0 hard failures**. The one
non-pass is the informational environment row for the `gpu-node-2` alias (section 4).
- Every sync HTTP request was intercepted at `httpx.HTTPTransport` and recorded; no real traffic.
- For each path below, the only host contacted was `10.10.10.2:8000`:

| Path (pinned code, unchanged) | x2-g0-qwen | x2-g0-mistral |
|---|---|---|
| qualification `Live.ttft` (`x2_qualify.py:291`) | ✅ | ✅ |
| health / target check (`check_target`, `/v1/models`, `/openapi.json`, `/metrics`) | ✅ | ✅ |
| trace-freeze server identity (`current_server_identity`: `/version`, `/metrics`, `/server_info`) | ✅ | ✅ |
| stage `server_start_fn` (`/metrics`) | ✅ | ✅ |
| pre-block and per-arm cache reset (`reset_and_verify`) | ✅ | ✅ |
| trace-freeze and runtime counter, frozen `VllmTokenizer` (`/tokenize`) | ✅ | ✅ |
| A3 sequential counter (`a3_counter`) | — | ✅ |
| runtime `BackendConfig.base_url` (`local.backend_for`; written to every run manifest) | ✅ | ✅ |

- **Static check.** None of the 12 X2 execution files contains an address or reads a G0 YAML directly.
- **Block subprocesses.** `python -m quotashift.cli experiment` inherits the environment. In a fresh subprocess,
  the pinned CLI refuses a G0 target without A4 (exit 2). With `X2-A4` set before the freeze, it refuses with "freeze
  has not been made", which shows the hook runs in subprocesses.

### 3.2 Fail-closed rules

| Case | Result |
|---|---|
| variable unset (forgotten override), both targets | refused |
| wrong value (`X2-A3`, `x2-a4`, `1`, empty), every target | refused |
| `X2-A4` without the A4 freeze | refused |
| A4-pinned file changed after the freeze | refused |
| target file tampered (any byte) | refused |
| `QUOTASHIFT_X2_SSH_HOST` → Wi-Fi or unresolvable | refused |
| **ordering:** approval passed and TTY "yes" typed, override forgotten (`x2_qualify` g0m0, `x2_stage` g0m0 calA, `x2_a2_stage` g0m1 main) | `TransportRefused` with **0 requests** and no qualification record written. The single qualification attempt is not consumed |
| no token, no TTY (`x2_qualify`, `x2_stage`, `x2_a3 stage`) | the frozen approval gate still refuses first, unchanged |

**Topology backstop.** 10.10.10.0/24 has no gateway and does not exist on the Wi-Fi LAN. If the Ethernet link drops,
requests fail; they cannot silently move to Wi-Fi.

**Post-run audit.** `x2_a4_validate.py --audit-results` accepts wired manifests and rejects Wi-Fi ones. It also
rejects an empty selection.

### 3.3 Counters, A2 and gate invariance

- **Qwen** keeps the frozen 16-worker `VllmTokenizer` with the frozen identity (base URL now wired).
- **Mistral** under A3 gets `SequentialMistralTokenizer`, 1 worker, with the `X2-A3` identity.
- A4 does not rebind any counter.
- **G0 offline matrix re-run** with `QUOTASHIFT_X2_TRANSPORT=X2-A4` set. It exercises the frozen generators, the A2
  stratified law and validator, every frozen offline gate, and A3 against the fault-injecting mock. It is
  **identical** to `reports/x2_g0/G0_OFFLINE_MATRIX.json` apart from timing and the nondeterministic negative
  control (§3.4).

### 3.4 Matrix equality

**Result: identical apart from timing**, with one expected exception, the nondeterministic negative control.

- **Run:** `QUOTASHIFT_X2_TRANSPORT=X2-A4 uv run --with sentencepiece python scripts/x2_g0_offline_matrix.py`,
  13:27:19–14:17:12 EST, wall 2,985.7 s (earlier run 3,081.0 s). Output: `reports/x2_a4/G0_OFFLINE_MATRIX_A4env.json`
  and `.log`, in `SHA256SUMS`.
- **Equal to `reports/x2_g0/G0_OFFLINE_MATRIX.json`:** `label`, `holds`, `analytic` (every rate 5–1000), `calA`
  (12 holds × 2 platforms), `main` (40 rates × 2 platforms; A2 law, validator and every frozen offline gate),
  `candidate_rates`, and `a3`:
  - the A3 sequential counter: calA holds 1.35, 2.0 and 3.0, and A2 main at 10, 50, 140 and 295 tok/s, all `True`;
  - the g0m0 and g0m1 counter classes.
- The milestone log lines are identical.
- **The only non-timing difference** is the negative control `frozen 16-worker counter, calA hold 1.35`, which runs
  against the mock that injects the trailing EOS whenever another `/tokenize` is in flight.
  - Its injection count depends on thread scheduling: 406 earlier vs 402 now.
  - So does the number of mis-calibrated requests: 3 vs 7.
  - **Both runs refuse** (`passed: false`, `TokenizedContextInvalid`), which is what the control must show.
- **Excluding `wall_s` and that control, the two JSON documents are equal.**
- **Conclusion:** with A4 active, the X2 and A2 generators, the A2 arrival law and its validator, every frozen offline
  gate, the Qwen frozen counter and the Mistral A3 counter behave exactly as before.

## 4. Updated B-X2-1 readiness evidence (`reports/x2/readiness/INDEX.md`)

| Record | ICMP (n=200) | HTTP `/health` (n=50) | Interface proof of the HTTP path |
|---|---|---|---|
| `…180358_after-ethernet` (gpu-node-2) | 0 % loss, median 0.67, p95 0.84, sd 0.13 ms | 25.4 ms: **Wi-Fi** (frozen URL) | none |
| `…181424_wired-gpu-node-2` | 0 %, 0.72 / 0.80 / 0.13 ms | 25.2 ms: **Wi-Fi** (frozen URL) | none |
| `…181340_wired-gpu-node-1` (out of scope) | 0 %, 0.56 / 0.59 / 0.04 ms | 25.5 ms: Wi-Fi, **a different host** (gpu-node-2) | none |
| **`…183150_wired-http-a4-gpu-node-2`** (corrected) | 0 %, 0.61 / 0.70 / 0.12 ms | **3.40 ms median, p95 6.21, sd 2.50: wired (A4 URL)** | port-8000 TCP peer on the wired subnet: 1, other: 0. Over the probe, host rx bytes were 68,408 on wired interfaces and **0** on wireless; `http_on_wired: true` |

- The first three records are unchanged and annotated in `INDEX.md`. The Wi-Fi ICMP-sd baseline is 22.5 ms.
- **SSH.**
  - The `gpu-node-2` alias resolves (`ssh -G`) to the Wi-Fi address, and A4 refuses it as `QUOTASHIFT_X2_SSH_HOST`.
  - The explicit wired destination resolves to 10.10.10.2 and works: the snapshot transport ran over it.
  - An SSH or ICMP path is not taken as proof of the workload path. Section 3.1 and the `http_path` evidence are.
- `~/.ssh/config` was not edited. A wired alias is an optional owner action:
  `Host gpu-node-2-wired` / `HostName 10.10.10.2` / `User tb`.

## 5. Host-hygiene findings (gpu-node-2, read-only, 2026-11-29 18:41Z; `…184142_host-preflight-gpu-node-2.json`)

| Item | Finding | Severity for G0 |
|---|---|---|
| vLLM env | `vllm0171`: vLLM 0.17.1, torch 2.10.0+cu128, transformers 4.57.6 | ✅ matches the pin |
| Running server | `vllm serve Qwen/Qwen2.5-7B-Instruct --revision a09a3545…`. Flags **equal** the g0m0 template; env **equals** the template (`VLLM_SERVER_DEV_MODE=1`, `HF_HUB_OFFLINE=1`, `CUDA_VISIBLE_DEVICES=0`, …). Up about 4.6 days; **not started by X2**. `/reset_prefix_cache` is listed; `/version` reports 0.17.1 | ⚠️ decision: `x1_g0_server.sh start` **refuses while a server runs**, so 2.1 needs a stop then start (a vLLM restart, owner approval) or an explicit reuse decision. **Fresh start recommended**, matching G1 and giving a server-start record |
| Snapshots | Qwen `a09a3545…` present (15 GB, safetensors ×4 + tokenizer). Mistral `c170c708…` present (14 GB: `consolidated.safetensors`, `params.json`, `tokenizer.model.v3`). Mistral tokenizer SHA-256 `37f00374…` **equals the A3 reference** | ✅ |
| GPU | RTX 3090, driver 595.99.02, P8, 0 % util. 19.8 GiB used, all by `VLLM::EngineCore`; **no other GPU process** | ✅ |
| Desktop | gdm and GNOME active. The display is on the **AMD iGPU** (drm vendor 0x1002), not the 3090 | low (CPU only). Stopping it is optional |
| k3s-agent | `activating` since 2026-11-19: a failing reconnect loop to an unreachable cluster, about 74 log lines per 10 min, 0 % CPU, 120 MB RSS; 0 containers | medium (periodic wakeups). **Stop recommended** |
| unattended-upgrades and apt | unattended-upgrades active. `apt-daily` fires at 19:37 tonight, `apt-daily-upgrade` at **06:40 Mon** (inside an 18 h window) | **high** (package installs and possible service restarts mid-stage). **Stop recommended** |
| Other timers in the window | `sysstat-collect` (every 10 min), `fwupd-refresh` 14:08, `anacron` 14:33, `update-notifier-download`, `systemd-tmpfiles-clean`, `logrotate`/`dpkg-db-backup` 00:00, `fstrim` 01:19, `man-db` 05:13, `motd-news` | low to medium. Stopping is recommended (in the script) |
| Memory and load | 30.5 GiB total, 25.7 GiB available, swap unused; load 0.00; 16 CPUs; disk 47 % used | ✅ |
| SSH snapshot transport | `x2_host_snapshot.py` over the wired destination: OK, vLLM pids found | ✅ |

**Prepared, not executed:** `scripts/x2_g0_host_hygiene.sh {status|plan|apply|revert} [--gdm]`.
- It uses `systemctl stop` only, for the current boot. It never disables or masks a unit.
- The prior state goes to `/run`; `revert` restarts exactly those units, and a reboot also restores everything.
- It refuses during a package operation.
- `status` and `plan` were run read-only. `apply` without sudo was confirmed to refuse (exit 3) before any action.

## 6. GO/NO-GO for g0m0 qualification

**NO-GO today; GO once the four conditions below are met.** Nothing in the methodology blocks it.

| # | Condition | Type | Status |
|---|---|---|---|
| 1 | A4 freeze (`x2_amend_a4`), committed, tree clean | **hard** (the loader refuses G0 without it) | ⛔ pending owner review |
| 2 | Server: stop the pre-existing vLLM and start via template 2.1 (fresh), or decide explicitly to reuse it | **hard** (`start` refuses while one runs) | ⛔ owner decision and approval (vLLM restart) |
| 3 | `QUOTASHIFT_X2_SSH_HOST` set to the wired destination; `x2_a4_validate.py --preflight --platform g0m0` gives `ready: true` | hard (A4 refuses otherwise) | ✅ available (`tb@10.10.10.2`); preflight currently fails only on #1 |
| 4 | Host hygiene `apply` (B-X2-2) | recommended (unattended-upgrades and apt are high risk over 18 h) | ⛔ owner sudo |
| — | B-X2-1 wired, vLLM 0.17.1, snapshots, no other GPU process, pins, tests | — | ✅ |
| — | `x2_qual_g0m0` token, interactive "yes" | per-step approval | ⛔ at run time |

## 7. Remaining owner approvals, in order

1. **Review A4** (this package and the amendment).
2. **A4 freeze:** `QUOTASHIFT_APPROVED=x2_amend_a4 uv run python scripts/pin_x2_a4.py --write`, then commit.
3. **Host hygiene:** `ssh -t tb@10.10.10.2 'sudo bash -s' -- apply < scripts/x2_g0_host_hygiene.sh`; optionally
   `--gdm`.
4. **Server decision:** fresh start (stop the pre-existing vLLM, then template start g0m0) or reuse.
5. **g0m0, per step:** `x2_qual_g0m0` → `x2_freeze_calA_g0m0` → `x2_cal_g0m0` → (low ≥ 10) `x2a2_freeze_main_g0m0`
   → `x2a2_main_g0m0`.
6. **g0m1, per step:** server restart to Mistral plus `x2_qual_g0m1` → `x2_freeze_calA_g0m1` → `x2_cal_g0m1` →
   `x2a2_freeze_main_g0m1` → `x2a2_main_g0m1`. All go through `x2_a3.py`.
7. After G0: hygiene `revert`; the cross-platform analysis needs its own approval and has not been run.
8. Optional: a wired SSH alias; AWS cleanup and the off-machine backup (unchanged from the earlier package).

## 8. Progress and ETA (NYC time)

| Block (this request) | Status | Time |
|---|---|---|
| P1 transport amendment (design, module, hook, pins, doc) | ✅ | 13:18–13:36 (18 min) |
| P2 SSH and readiness (corrected wired record, index) | ✅ | 13:31–13:42 (11 min) |
| P3 host preflight (record, hygiene script) | ✅ | 13:32–13:42 (10 min) |
| P4 offline validation: A4 matrix 53/54 (0 hard), pytest, ruff, mypy | ✅ | 13:30–13:41 |
| P4 G0 matrix re-run under A4 env: identical (§3.4) | ✅ | 13:27:19–14:17:12 (49 min 46 s; earlier 51 min 21 s) |
| P5 report and commit | ✅ | 13:42–14:20 |

**G0 campaign blocks: 0 / 14 done (0 %).**
- Per platform, 7 blocks: qualification, calA freeze+pin, calA stage, rates+main files, main freeze+pin, main
  stage, evidence.
- Estimates are G1 actuals (`docs/X2_G0_READINESS.md` §5): g0m0 ≈ 9.0 h, g0m1 ≈ 9.3 h.
- Main is ≈ 5.3 h per platform, calA ≈ 1.4 h, qualification ≈ 1.2 h.

**Before the first GPU minute:**
- owner review, then the A4 freeze (≈ 15 min of owner time plus review);
- hygiene (≈ 5 min);
- fresh server start (≈ 2–5 min model load).

**Remaining G0 experiment time:** ≈ 18.3 h of wall clock (≈ 17 GPU-h on the owned 3090, $0 AWS), if every gate passes
and no rerun is needed. Each allowed rerun adds its block's duration.

**Critical path:** A4 review → A4 freeze → hygiene and server start → g0m0 (qualification → calA → rate selection →
A2 main) → server restart to Mistral → g0m1 (same, via A3) → cross-platform analysis (own approval).
- If approvals follow each step immediately, g0m0 needs about 9 h and g0m1 another 9.3 h.
- Starting at about 15:00 EST today, g0m0 would finish about 00:00 and g0m1 about 09:30 on Mon 11-30, with no
  waiting for approvals between steps.
