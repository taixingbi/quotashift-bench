# Protocol X2: Amendment A4, G0 wired transport

**Status:** FROZEN. Owner approval 2026-11-29: "CONDITIONAL GO", approving `x2_amend_a4` after review of the draft
and its offline validation at `f50ef78` and `40ce750`. Pinned by `experiments/x2_a4/AMENDMENT_A4_SHA256.json`
(`pin_x2_a4.py --write`, token `x2_amend_a4`).
- The pinned text and code equal the reviewed draft. The only change is this status block and section 8.
- No G0 qualification, freeze or stage has been run under A4 at freeze time.

**Identifier:** `X2-A4`. Activation: `QUOTASHIFT_X2_TRANSPORT=X2-A4`.

**Owner decisions (2026-11-29):**
1. Both G0 models stay on gpu-node-2 (RTX 3090) and run sequentially: g0m0 (Qwen), then g0m1 (Mistral).
2. G0 uses the wired network 10.10.10.0/24. The Mac runner is 10.10.10.10. gpu-node-2 serving and SSH are 10.10.10.2.
3. gpu-node-1 is outside the X2 measurement campaign.
4. X2-A2 is used for both G0 main stages. X2-A3 is used only for Mistral token counting (g0m1).
5. Every existing frozen X2, A2, A3, X1, A1 and v5 artifact is preserved.

**Review package:** `docs/X2_AMENDMENT_A4_REVIEW.md`. Offline matrix: `reports/x2_a4/A4_OFFLINE_VALIDATION.json`.

## 1. Why

1. B-X2-1 (`docs/X2_DEPLOYMENT_READINESS.md`, `docs/X2_G0_READINESS.md`) requires both ends of the G0 measured path
   to be wired. That requirement predates every G0 measurement and is unchanged.
2. The X2 Freeze 1 target files `configs/targets/x2-g0-qwen.yaml` and `x2-g0-mistral.yaml` pin
   `backend_url: http://192.168.86.176:8000`, the gpu-node-2 **Wi-Fi** address. They were frozen before the wired
   network existed.
3. The wired network now exists. Its readiness records are `reports/x2/readiness/2026-11-29T18*.json`. It has no
   gateway and is not routed, so the frozen URL can never reach gpu-node-2 over Ethernet.
4. Without A4, every G0 request (workload, `/tokenize`, `/metrics`, cache reset, identity) would travel over Wi-Fi and
   violate B-X2-1. The pinned target files cannot be edited, so the correction must be a separately versioned overlay.

## 2. What changes

1. **New module `src/quotashift/x2/transport_a4.py`.** `apply(name, raw, path)` overlays exactly one field, for
   exactly two target names:

   | Target | Frozen file SHA-256 (X2 Freeze 1) | `backend_url` frozen | `backend_url` effective |
   |---|---|---|---|
   | `x2-g0-qwen` | `e20f5e4d…4cc4144` | `http://192.168.86.176:8000` | `http://10.10.10.2:8000` |
   | `x2-g0-mistral` | `0cbb88dc…faee03` | `http://192.168.86.176:8000` | `http://10.10.10.2:8000` |

   - The overlay applies only if the file bytes equal the X2 Freeze 1 pin and the URL equals the frozen value.
   - It raises if the result would differ from the frozen file in any field other than `backend_url`.
2. **Loader hook in `src/quotashift/targets.py`.** No earlier manifest pins this file; A4 pins it.
   - `load_target` passes the parsed YAML through `transport_a4.apply` before validation.
   - `load_target` is the single loader behind every X2 execution path:

     | Path | Where the URL is used |
     |---|---|
     | qualification | `x2_qualify.py` `Live(t.backend_url, …)` |
     | calA and main trace freezes | `freeze_x2_traces.py`, `freeze_x2_a2_traces.py`: `VllmTokenizer`, `current_server_identity` |
     | stage drivers | `x2_stage.py`, `x2_a2_stage.py`: `/metrics` server-start probe; `target` passed to `v5_stage.run_block` for the pre-block cache reset |
     | block subprocesses | `python -m quotashift.cli experiment` → `active_target()`, then `local.py`: backend, `/metrics`, runtime `VllmTokenizer`, per-arm cache reset |
     | A3 wrapper | `x2_a3.py`, which runs the same frozen drivers in-process |
     | health and identity probes | `check_target`, `probe_capabilities`, `model_revision_provenance` |

   - None of these files contains an address or reads a G0 YAML directly. This is checked by the validator.
3. **Pins `scripts/pin_x2_a4.py`** (`--candidate`, `--write` with token `x2_amend_a4` and write-once, `--check`).
   - The manifest pins this document, `transport_a4.py`, `targets.py`, `pin_x2_a4.py` and `x2_a4_validate.py`.
   - It records the SHA-256 of the v5, X2 Freeze 1, A2, A3, X1 and A1 manifests.
   - `--check` and `--write` require `pin_v5.check()` and `pin_x2_a3.check()` to pass. The A3 check re-verifies A2,
     X2 Freeze 1, X1 and A1. They also require the A4 scope hashes to equal the X2 Freeze 1 target pins.
4. **Validation, preflight and audit `scripts/x2_a4_validate.py`** (section 6).
5. **Non-pinned support** (not part of the frozen surface):
   - `scripts/x2_network_readiness.py` measures `/health` on the A4 effective URL and records which URL kind it
     measured.
   - Runbook commands gain `QUOTASHIFT_X2_TRANSPORT=X2-A4` and a wired SSH destination.

## 3. Fail-closed rules

For `x2-g0-qwen` and `x2-g0-mistral`, `load_target` raises `TransportRefused`, a `ValueError`, in each of these cases:

| Condition | Result |
|---|---|
| `QUOTASHIFT_X2_TRANSPORT` unset (**forgotten override**) | refused. It never falls back to the Wi-Fi URL |
| set to any value other than `X2-A4` (for any target, so a typo cannot pass silently) | refused |
| target file bytes differ from the X2 Freeze 1 pin, or URL is not the frozen value | refused |
| A4 manifest missing, or any A4-pinned file or earlier manifest changed | refused. A draft amendment cannot run live |
| `QUOTASHIFT_X2_SSH_HOST` set but `ssh -G` (local config only) does not resolve it to `10.10.10.2` | refused |

- **Where the refusal lands.** The frozen live drivers load the target after their own approval-token and TTY
  checks and before any request.
- **Effect on qualification.** A forgotten override therefore stops the process before any traffic and before any
  record is written. For qualification, which has one run per platform and no retry, the attempt is not consumed.
- **Validation.** The validator checks this ordering for `x2_qualify`, `x2_stage` and `x2_a2_stage`.
- **Network topology.** Independently of A4, 10.10.10.0/24 is not routed. If the runner's Ethernet link is down,
  requests to 10.10.10.2 fail; they cannot silently move to Wi-Fi.
- **Other targets.** For every other target the hook returns the parsed YAML unchanged. G1, X1 and v5 targets are
  unaffected.

## 4. What does not change

1. Not a byte of any v5, X2 Freeze 1, X2-A2, X2-A3, X1 or A1 artifact or manifest, including both G0 target files
   (`git diff` touches no pinned path; review section 2).
2. Model, revision, `max_model_len`, `gpu_type`, `gpu_telemetry: none`, vLLM 0.17.1 and its flags (`x1_g0_server.sh`
   already binds `0.0.0.0:8000`), the host (gpu-node-2) and the sequential g0m0 → g0m1 order.
3. Prompts, request shapes, token counts, both counters (frozen 16-worker `VllmTokenizer` for Qwen; A3 sequential
   counter for Mistral), seeds, the X2 and A2 arrival laws, the calA grid, the rate rule, SLOs, the 1.25 threshold,
   every gate, the hypotheses, the Holm family, the analysis and "no interim looks".
4. Approval tokens and their order. A4 adds one token, `x2_amend_a4`, for its own freeze only.

## 5. Estimand argument

1. The X2 estimand is victim degradation under matched budgets on a fixed serving configuration. The client-to-server
   network path is part of the measurement apparatus, not part of the serving configuration or the workload.
2. The protocol already required that path to be wired (B-X2-1) for every G0 measurement. A4 brings the frozen target
   address into line with a requirement fixed before any G0 data. It does not choose anything after seeing results.
3. No G0 qualification, calibration or main measurement exists. A4 is prospective and reinterprets no completed
   result. g1m0 and g1m1 (AWS, in-VPC) used neither address.
4. A forgotten or broken override yields a refusal and no data. A Wi-Fi measurement labelled as wired is not a
   possible outcome. Every run manifest also records the effective `backend_info.base_url`, and
   `x2_a4_validate.py --audit-results` rejects any G0 manifest whose URL is not `http://10.10.10.2:8000`.

## 6. Offline validation and evidence

- `uv run python scripts/x2_a4_validate.py --out reports/x2_a4/A4_OFFLINE_VALIDATION.json`.
  - No network: every sync HTTP request is intercepted at `httpx.HTTPTransport` and recorded.
  - It uses a temporary manifest; the real freeze is never written.
  - Sections: pins, fail-closed (fresh subprocesses and the pinned CLI), overlay, invariance of all other targets,
    the host contacted by each execution path, counters, SSH resolution, approval/refusal ordering, and audit.
- `QUOTASHIFT_X2_TRANSPORT=X2-A4` re-run of `scripts/x2_g0_offline_matrix.py`. The output must equal
  `reports/x2_g0/G0_OFFLINE_MATRIX.json` apart from timestamps, which shows the A2 law, the frozen gates and the A3
  counter are unchanged.
- Runner preflight, read-only with no traffic:
  `uv run python scripts/x2_a4_validate.py --preflight --platform g0m0`.
- Post-run audit: `uv run python scripts/x2_a4_validate.py --audit-results results/x2_g0m0_* results/x2_g0m1_*`.

## 7. What a wired route does and does not prove

- An SSH session or ICMP reply over 10.10.10.2 proves only that that path works. It does not prove the workload used
  it.
- The workload uses Ethernet because:
  - the effective `backend_url` host is 10.10.10.2;
  - 10.10.10.0/24 is reachable only through the runner's Ethernet interface (no gateway, not on the Wi-Fi LAN);
  - each run manifest records the URL actually used.
- The corrected readiness record also captures host-side evidence while it probes `/health`:
  - the TCP peer of port 8000 is 10.10.10.10;
  - interface byte counters move on enp12s0, not on the Wi-Fi interface.

## 8. Procedure after review (each step needs its own owner approval)

1. Owner review of this draft and `docs/X2_AMENDMENT_A4_REVIEW.md`: **DONE** 2026-11-29 (conditional GO for g0m0).
2. A4 freeze: `QUOTASHIFT_APPROVED=x2_amend_a4 uv run python scripts/pin_x2_a4.py --write`, then commit: **DONE**
   with this status.
3. Runbook `docs/X2_G0_RUNBOOK.md` with `QUOTASHIFT_X2_TRANSPORT=X2-A4` and
   `QUOTASHIFT_X2_SSH_HOST=<wired destination>` on every live command. Existing tokens are unchanged
   (`x2_qual_g0m0`, `x2_cal_g0m0`, …).
