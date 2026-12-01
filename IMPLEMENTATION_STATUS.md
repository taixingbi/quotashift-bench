# QuotaShift — Implementation Status

Legend: ✅ done · 🟡 partial · ⬜ not started · 🚫 blocked (needs approval/quota)

Snapshot of RISK-Sched preserved as commit `273a57c` (first commit on `main`).

## Phase 0 — scaffold + local mock ✅
- ✅ `ScenarioConfig` with strict schema, fail-closed safety block, private-endpoint allowlist.
- ✅ Deterministic, phase-aware schedule compilation reusing `workload.generator` (stable SHA-256).
- ✅ Mock vLLM: `/v1/chat/completions` (+ `/v1/completions`), streaming + non-streaming, `usage`.
- ✅ JSONL events + per-request rows + Parquet via the shared recorder/runner.
- ✅ CLI: `validate`, `dry-run`, `run-local --mock`, `summarize`, `doctor`, `mock-server`.
- ✅ `experiments/{smoke,baseline,stateful_sequences}.yaml`.
- ✅ Tests: schema, replay/determinism, end-to-end mock.

## Phase 1 — gateway + tenant accounting ✅
- ✅ FastAPI gateway: `/healthz`, `/v1/chat/completions`, `/metrics`.
- ✅ Synthetic-tenant bearer auth (unknown → 401); per-tenant attribution (no misattribution).
- ✅ Fixed hard caps (per-tenant/total requests, per-request input/output, global in-flight, run deadline),
  fail-closed; idempotent per-request records (replay → 409); token ledger isolation (no borrowing).
- ✅ Private-only egress forwarder; rejects external backends and body URL overrides.
- ✅ Tests: attribution, budgets, idempotency, egress.

## Backend target toggle ✅
- ✅ `configs/targets/{aws,selfhost}.yaml` + `active.yaml`; `quotashift target {list,show,use,check}`; `QUOTASHIFT_TARGET`.
- ✅ Active: `selfhost` (Qwen2.5-7B-Instruct @ 192.168.86.173:8000, max_model_len 4096; `target check` OK 2026-11-19).
- ✅ `run-local --live` (self-hosted only); gateway falls back to active target. See ADR-Q09.

## Phase 2 — synthetic scenarios (B0, A1–A5) ✅
- ✅ Phase program + shapes (short/context_heavy/decode_heavy/mixed) and patterns (steady/burst_bounded).
- ✅ Matched-budget accounting + fail-closed gate (`quotashift budget`; `dry-run` reports it). Pre-registered
  `comparison.budget_tolerance`; token budget gated on the *total* (prefill+decode). Discrepancies
  (incl. requested vs realized) always reported. ADR-Q10.
- ✅ Every attack has an in-process, seed-stable control (victim traffic identical):
  B0 benign-only (`baseline.yaml`); A1 `uniform_arrivals` (`a1_burst_arrivals.yaml`);
  A2 `matched_total_short` (`a2_prefill_heavy.yaml`); A3 `matched_total_short` (`a3_decode_heavy.yaml`);
  A4 `homogeneous_mixture` (`a4_mixed_shapes.yaml`); A5 `shuffled_phase_order` (`stateful_sequences.yaml`).
  Measured match: A1/A5 exact; A2/A3 total tokens <0.4%; A4 exact count, total <0.1% — all seeds.

## Phase 3 — AWS Terraform ✅ (prepared; nothing deployed)
- ✅ `fmt`/`validate`/`test` (mock provider, 10 runs). Private `nat` default; one shared GPU vLLM (desired 0);
  gateway + generator Fargate (desired 0 / run-task); Cloud Map; S3/ECR/logs; cost-gate variables + check blocks.
- 🚫 Real `plan`/`apply`: owner-run and approval-gated. Known blockers in `docs/TERRAFORM_PROPOSAL.md`
  (G/VT vCPU quota = 0; account using root access keys).

## Phase 4 — controlled integration experiment ⬜ (needs approval)
## Phase 5 — attack-effect validation analysis ✅ (pipeline; validated on local mock)
- ✅ `quotashift experiment <scenario> --reps N --mock|--live`: runs attack + matched control over seeds
  `seed..seed+N-1` (identical serving config), then analyzes. ADR-Q11.
- ✅ Per-matched-seed victim degradation ratio (`ttft_p95`/`e2e_p95`), completed vs timed-out separated,
  warm-up excluded; attack-success rate vs pre-registered threshold; budget-normalized slowdown; bootstrap CI.
- ✅ Emits `summary.csv`, `summary.md` (with verdict incl. negatives), `figure_*.png`, `manifest.json`
  (per-seed budget report, run dirs, commands). Mock output labelled `synthetic_backend: true`.
- ✅ First live run (self-hosted vLLM 0.17.1, Qwen2.5-7B-Instruct, 2026-11-20). A3–A5 at 5 seeds; A1/A2
  re-run at 20 seeds (42–61). Historical headline: A2 prefill-heavy 3.19× (CI [2.66, 3.75], 95% success).
  **SUPERSEDED** by the corrected analysis (ADR-Q16/Q17; see README "Current findings"):
  - The pre-registered metric was backend TTFT.
  - The token-matched control failed to execute its budget: 4,573/5,700 competitor requests completed, control-victim
    gateway queue P95 ≈ 58 s, 60% censored.
  - User-facing TTFT ratio is 0.018 and the validity gates fail.
  - The historical number is kept as measured; do not cite it as a prefill effect.

  A1 burst 1.59×
  (CI [1.53, 1.65], 70%); A3/A4/A5 negative under matched budgets. All budgets matched on every seed; zero
  attack-arm timeouts. See `docs/RESULTS_selfhost.md`.
- ⬜ AWS measurements still blocked on quota. More A3–A5 reps held pending owner approval.

## Phase 6 — optional paper-strengthening 🟡
- ✅ A2 prefill-concentration dose-response (L=128/256/512/768/1024, fixed ~30k-token budget, 5 seeds/point,
  each point its own matched pair). Monotonic at the concentrated end (512→768→1024: 2.14→3.00→3.16×).
  **SUPERSEDED**:
  - Every sweep point fails the ADR-Q17 gates. The control could not run its budget: control-victim gateway queue P95
    51–58 s, 19–53% censored.
  - User-facing TTFT ratios are 0.012–0.106.
  - Values are kept as measured; see `docs/RESULTS_selfhost.md` banner.
  Caveat: fixed budget couples L to request rate, so the low-L end mixes prefill length with queue pressure.
- 🟡 Rate-matched A2 sweep (`a2_rate_in{128,256,512,768}`, ADR-Q12): scenarios + tests + dry-runs done and
  pre-registered; live run pending owner approval (~50 min self-host GPU).
- ⬜ Second engine / vLLM version; second GPU type (AWS, blocked on quota).
- ✅ Temporal order with token composition and offered load held fixed: covered by A5 (negative, n=5).
- ⬜ Paper draft (`paper/` is empty).

## Phase 7 — consolidation, protocol v2, E-series prep (2026-11-21) ✅ (prepared; no full runs)
- ✅ Historical results/reports archived + verified outside the repo (docs/HISTORICAL_ARCHIVE.md); checksum test.
- ✅ One gateway engine (`core.Gateway`) for the live runner and the FastAPI adapter (ADR-Q14); `multitenant/`
  prototype migrated/documented and removed. Hashed keys, RPM/TPM (tenant + global) with reservation →
  actual-usage reconciliation and refunds, queue capacity/timeout, streaming passthrough, disconnect cleanup,
  retry/idempotency, optional vLLM-tokenizer input estimate. Defaults reproduce historical behaviour.
- ✅ Engine counter deltas per arm (resets, unrelated traffic, prefix-cache hit ratio); GPU telemetry via
  nvidia-smi / SSH prefix / DCGM / `quotashift gpu-exporter`; run manifests record path, policy, limits,
  backend identity, vLLM version, GPU type, cache config, actual counts.
- ✅ Workload: `constant`/`poisson` patterns, `long_context` shape, `rate_matched_short` control,
  controlled-dimension descriptors, `--path direct|gateway`, scenario-level gateway limits.
- ✅ Protocol v2 (ADR-Q13): per-arm salted nonce (budgets unchanged), counterbalanced arms, cache on/off
  pre-check. `experiments/v2/` (A2–A5 + rate sweep, cache on/off) and `experiments/eseries/` (E0–E6).
- ✅ Live harness smokes on .173 (2026-11-21): v2 paired smoke (2 seeds) — all 4 arms prefix-cache hit 0.000,
  engine tokens == client tokens, no unrelated traffic, 0 preemptions; HTTP gateway smoke — exact tokenizer
  estimate, RPM 429, streaming usage, disconnect cleanup. Harness validation only; no findings claimed.
- ⬜ Suite R (A2–A5 v2 replication, cache on/off) and E0–E6 runs — see `experiments/PLAN.md`; GPU exporter on host.

## Phase 8 — A7–A9 (protocol v3) ✅ designed, implemented, run (Suite S, 2026-11-21) and audited
- ✅ Design/pre-registration: docs/A7_A9_EXPERIMENT_DESIGN.md (hypotheses, threat model, controls, endpoints,
  confounders, falsification; dated amendments). ADR-Q15.
- ✅ Prefix-structure, lifecycle plans/client, stream cancel, verified cache reset, cost accounting, CI
  classification, stop-on-leak. 19 configs in `experiments/v3/` (+ smokes); all pass the matched-budget gate.
- ✅ GPU smokes 2026-11-21 (2 paired seeds each, ~16 min GPU): A7-V hit 0.000/0.000; A7 hit 0.52–0.55 (shared) vs
  0.19–0.23 (unique), realized prompt tokens equal across arms; A8 no leaks, engine drain ≤ 0.05 s, retries 6/6
  bounded; A9 primary unavailable (no power), secondaries populated. Harness validation only — no findings.
- ✅ Suite S run 2026-11-21; forensic audit + corrected analysis (ADR-Q16/Q17); v3 long-context blocks invalidated,
  v3.1 reruns recorded — see experiments/PLAN.md.

## Phase 9 — Protocol v4 (feasibility-calibrated, real-token) ✅ complete (2026-11-22)

**Design.** `docs/PROTOCOL_V4.md` (ADR-Q18) is frozen.
- 45 generated YAMLs in `experiments/v4/`.
- `experiments/v4/FROZEN_TRACES.json` holds 278 arm traces tokenized on the live Qwen2.5 tokenizer and enforced before
  sending.
- Thresholds, candidate loads, controls and validity gates are unchanged since the freeze (commit 46e37f6).

**Server.** Same vLLM server start (1795268683.89) for every v4 run.
- `max_num_seqs` 256 and `max_num_batched_tokens` 2048 are inferred, not verified.
- The model revision is **unverified**: the server reports `revision=None`.

**Stages.** Every block in every stage exited 0, passed every validity gate, and passed the telemetry,
cache-isolation and request-conservation checks.

| Stage | Commit | Blocks | Arms | Wall time |
|---|---|---|---|---|
| Smokes | 46e37f6 | 4/4 | — | 10.7 min |
| Calibration | 46e37f6 | 9/9 | — | 48 min |
| R1 at L\* = 200 | 05ae0ed | 3 × 5 seeds | 30 | 76 min |
| R2-F (8 sizes) + R2-B (6 sizes) | 6c5615b | 14 × 3 seeds | — | — |
| R3 direct | 6c5615b | 5 | — | — |
| R2 + R3 together | 6c5615b | 19 | 122 | 5 h 10 min |

**Calibration.** Gateway saturation was within the 0.25 limit at L200 for P/D/S. D failed it at L300 (0.367), and D and
S failed it at L400. The frozen monotone rule therefore gives **L\* = 200**. No probe was rerun.

**Interpretation constraints (part of the accepted state):**
- **R1** matches real authorized token budgets, but it *intentionally* varies request count and input/output composition
  (P 23 × 1024/32 and D 75 × 64/256, against about 190 × 64/64 short).
- **R3** compares two execution paths with different admission (8-slot FCFS gateway vs none) and batching (engine
  concurrency up to 25 direct). It is not a measurement of isolated gateway software overhead.
- **R2** has 3 seeds per point and is descriptive only, not strong inferential evidence. The frozen regime and
  limiting-resource classifiers under-report victim harm (KNOWN_LIMITATIONS); the frozen classifications are kept.

**Results.**
- **R1:** A/A 0.956 (negative); prefill vs short 1.047 (negative); decode vs short 4.36 [2.24, 6.34] (supported).
- **R3:** decode replayed direct to vLLM gives 0.996 [0.958, 1.026] (negative). The R1 decode effect is gateway
  admission queueing.

Full numbers are in `experiments/PLAN.md`. Raw reports are local and gitignored (`reports/v4/`).

## Phase 10 — Protocol v5 (S/A/B complete) → X1 (closed at G0) → X2 (G1 complete; G0 blocked on owner)

Design: `docs/PROTOCOL_V5.md` (FROZEN 2026-11-24). ADR-Q19 accepted. No v5 stage is approved for GPU execution.

| §9 item | Status |
|---|---|
| 1–7: schema, 23 YAMLs, frozen schedule, FCFS predictions with leakage guard, decision rules, histogram buckets | ✅ (`tests/unit/test_v5_protocol.py`) |
| 8: run-level loader (`scripts/v5_analysis.py --stage A\|B`) | ✅ mock-tested end to end (`tests/integration/test_v5_mock.py`, plumbing only). Operational choices in §9.1 await owner review |
| 9: gates `cap_configured`, `server_identity`, `occupancy_reconstruction` | ✅ unit + mock tests; the simulator now applies the cap (mock fidelity fix) |
| 10: stage driver `scripts/run_v5.sh` (`v5_stage.py`) | ✅ mock dry run of smoke + A + B: 23/23 blocks; stop/rerun/server-identity/budget/refusal tests |
| 11: sanitized raw-data export + SHA-256 verify (`export_v5_raw.py`) | ✅ tests; trial on real v4 R1 output (scratch): 0 leaks |
| P1 host verification | ✅ passed 2026-11-24 (`experiments/v5/HOST_VERIFICATION.json`): vLLM 0.17.1, same server start as v4, max_num_batched_tokens 2048 (log), max_num_seqs 256 (owner-approved source-default inference), snapshot a09a354… (verified_by_exclusion, owner-accepted) |
| Freeze commit 1 | ✅ 2026-11-24: `docs/PROTOCOL_V5.md` FROZEN, ADR-Q19 ACCEPTED, pins in `experiments/v5/FROZEN_SHA256.json` |
| P2 live trace freeze + Freeze commit 2 | ✅ 2026-11-24: 46 scenarios, 776 arm traces, 241,918 requests, 17,471,044 tokens, all exact; `/tokenize` only (generation counter unchanged); pin in `experiments/v5/FROZEN_SHA256_COMMIT2.json` |
| Stage S | ✅ 2026-11-23 20:57–21:07 local (10.7 min vs 14.9 est), owner-approved, commit 81be372: 4/4 blocks passed every gate, no flags; cache resets verified; one server start; preemptions 0, prefix hits 0, no unrelated traffic; engine-queue buckets captured. Smokes are never analysed |
| Stage A | ✅ 2026-11-23 21:10 – 2026-11-24 07:09 local (598.9 min vs 648 est), owner-approved, commit 167ecb0 (clean): 12/12 blocks passed every gate, no flags, no reruns; cache resets verified; one server start (1795268683.89) before/after every block; occupancy reconstruction 1.000, alignment lag 0.000 s (scraper offset 0.142–0.153 s); censoring 0; no unrelated traffic. Raw output git-ignored |
| Stage A export | ✅ 2026-11-24 07:16: 1837 files (12 report dirs + 240 run dirs, complete), sanitization rules v1, regex gate passed, `verify` clean, independent privacy scan clean (text + 720 parquet files); tarball sha256 `6e0cd5a11412074fc72aee5af20a7fd5add6d23eee3ec3985d7c502da0328415` (22,641,308 B), manifest `reports/v5/RAW_DATA_MANIFEST_A.json`; tarball not yet attached as a release asset (owner decision); raw data unchanged (checksummed before/after) |
| Stage A analysis | ✅ 2026-11-24 07:17, frozen `scripts/v5_analysis.py` (pins verified): `reports/v5/ANALYSIS_A.md`, `reports/v5/analysis_A.json`. H1 supported, H2a supported, H2b equivalent, H3 supported, H4 not supported ((a) fails; (b), (c) hold), H5 supported, H6 equivalent at C8/C16/C32. Awaiting scientific review |
| Stage B | ✅ 2026-11-24 07:33–13:26 local (352.7 min vs 378 est), owner-approved after preflight (archive re-verified + backed up, salt preserved, tree clean, pins intact, host re-verified read-only: same process/argv/limits/snapshot), commit 2418751 (clean): 7/7 blocks passed every gate, no flags, no reruns, one server start; censoring 0 |
| Stage B export | ✅ 1072 files (7 report dirs + 140 run dirs, complete), same salt as A, regex gate + `verify` + independent privacy scan clean (text + 420 parquet); tarball sha256 `81ce39baeccd9a4ce736474c5e1c314c2104b0742cced387d24e58a694c7d49a` (17,846,895 B), manifest `reports/v5/RAW_DATA_MANIFEST_B.json`; not attached as a release asset (owner decision); raw data unchanged |
| Stage B analysis | ✅ frozen `scripts/v5_analysis.py`: `reports/v5/ANALYSIS_B.md`, `reports/v5/analysis_B.json`. F1/F2/H4 (L200-defined) identical to Stage A; H3 supported (30/30 incl. 12 extrapolated L400 scores), H5 supported (n 300); L400 C8 D vs S 18.1× [12.5, 26.2] (threshold not above noise: A/A L400 C8 noisy), attack-arm SLO 0.346 vs 0.997. Awaiting scientific review |
| Consolidated v4/v5 report | 📝 draft for review 2026-11-24: `docs/RESULTS_V4_V5.md` (confirmatory / descriptive L400 / post-hoc separated; threats to validity; backup checklist), figures + tables `reports/v5/consolidated/` (`scripts/v5_consolidated.py`, read-only), raw inventory `reports/RAW_ORIGINAL_SHA256.txt`; cross-platform design `docs/PROTOCOL_X1_CROSS_PLATFORM_DRAFT.md` (not approved, not run) |
| X1 P0 (read-only) | 📝 2026-11-24: `docs/X1_M1_COMPATIBILITY_AUDIT.md`, `docs/X1_P0_REPORT.md`, draft rev 2 `docs/PROTOCOL_X1_CROSS_PLATFORM_DRAFT.md`, power `reports/x1/P0_POWER.md` (`scripts/x1_power.py`). Nothing provisioned/downloaded/frozen. Owner decisions 2026-11-24: g6.xlarge (no quota request), fp16, n=24 X-a/X-d, 1.25 primary → draft rev 3 (host CPU/RAM confounder treatment, preflight checks, AWS ≈ $36 plan / $51 pessimistic, $60 cap). Rev 4 (2026-11-24): two-phase preflight, observable load criteria, tokenization rationale, sampler measured 0.046% core; X1-B checklist + IAM policy drafts (0 Access Analyzer findings); aws_ops.sh refuses root. X1-A: rev 4 approved FINAL (not frozen). X1-B: roles quotashift-x1-readonly/-operator created (simulator 23/23); owner next: create user quotashift-x1-owner + MFA + profiles, then root-key retirement |
| X1-E (AWS prep, repo only) | ✅ 2026-11-24: g6.xlarge-only TF, AMI + vLLM 0.17.1 digest pinned, X1 argv/dev mode, host-sampler daemon, x1-g1 targets, AWS-id export gate; tf test 13/13; read-only plan as x1-readonly: 58 add / 0 change / 0 destroy (both models). Before X1-J: owner/budget email, state bucket |
| X1 offline preparation | ✅ 2026-11-24: infra complete offline (Cloud Map vLLM DNS, in-process gateway, runner + results sidecar, state bootstrap, budget/stop/destroy tests; tf 19/19 + 2/2; plans 62/62/65/7 add, 0 change); X1-G candidate (generator, predictor, analysis, stage driver, pinning; Freeze 1 NOT executed); reports docs/X1_FREEZE_CANDIDATE.md, docs/X1_AWS_DEPLOYMENT_READINESS.md. Blockers B1–B7 |
| X1 B1 + Freeze 1 preparation | ✅ 2026-11-24: B1 applied + verified (live = reviewed 9727889; trust unchanged; simulator 23/23 + 54/54); per-phase trace-freeze ordering implemented + tested; H5 params locked; clock alignment + platform identity gates; owner/budget config git-ignored; deploy/stop/run-stage guards; Freeze 1 manifest in docs/X1_FREEZE1_REQUEST.md (NOT executed) |
| X1 closeout | ✅ 2026-11-25: X1 closed at G0 preflight (g0m0 not admissible: A1 FAIL `fb81bef`, equivalence not established; no confirmatory X1 data). `docs/X1_CLOSEOUT.md`; X2 draft proposal `docs/PROTOCOL_X2_DRAFT.md` (not approved, not frozen) |
| X2 offline preparation | ✅ 2026-11-25: protocol rev 2 (freeze candidate), instrumentation spec + host audit, Q1 sizing (T1s, K 64 x M 40), generator/stage/qualify/analysis/freeze/pins + tests, G1 snapshot daemon (TF, off by default), backup manifest. X2 Freeze 1 NOT executed; nothing live |
| X2 Freeze 1 + G1 orchestration | ✅ 2026-11-25: X2 Freeze Commit 1 (`4704eb3`, = 6fc5707 candidate); aws_ops x2-inputs + X2 run-stage (ECS Exec qualification); runner entry wrapper; image/entryPoint fixes; readiness check + Wi-Fi baseline; campaign runbook. Nothing live |
| X2 g1m0 (AWS L4, Qwen) | ✅ 2026-11-25/26: qualification + calA 6/6; low 10 tok/s; the frozen coverage gate refused the original main freeze (`81e9e4f`) → Amendment A2 (stratified competitor arrivals) FROZEN `08b8a27`; A2 main 4/4 blocks, no reruns (`ec0bf6d`); GPU terminated; descriptive summary only |
| X2 g1m1 (AWS L4, Mistral) | ✅ 2026-11-26/27: qualification PASS; calA freeze refused (live mistral-mode `/tokenize` adds a trailing EOS under concurrency, `aac5bec`/`990774e`) → Amendment A3 (sequential counting) FROZEN `72e6681`; calA 6/6; low 10 tok/s; A2 main 4/4 blocks, 14/14 gates per cell (`7ae04c3`); GPU terminated; descriptive summary only |
| X2 AWS evidence audit | ✅ 2026-11-27 (read-only): 3,287/3,287 S3 objects == local mirror; CloudWatch exported; cleanup **proposed, not executed** (`docs/X2_AWS_EVIDENCE_AND_CLEANUP.md`). No off-machine backup yet (owner action) |
| X2 G0 (owned RTX 3090: g0m0, g0m1) | ✅ 2026-11-30: **both platforms COMPLETE.** **g0m0** (Qwen2.5-7B @ `a09a3545`): qualification PASS (`8339a18`, interactive, 53.4 min); calA 6/6 blocks (82.5 min, `b712973`); low 205 tok/s (`ac0ac78`); A2 main X2a–X2d 4/4 blocks (312.8 min, `a4fc81a`); evidence + A4 transport audit OK (`811e25e`); under A5 `a5-20261129-dfb9a977`. **g0m1** (Mistral-7B-v0.3 @ `c170c708`, A3 counter): qualification PASS (55.1 min); calA 6/6 (84.2 min); low 215 tok/s; A2 main 4/4 blocks (316.6 min, `7810bf3`); evidence + A4 audit OK (`0574b21`); under A6 `a6-20261130-3ab624a5` (completed `3e55d9b`). Every block passed with verified cache reset; no reruns. **Operational deviations** (audit records unchanged): A5 `a5-20261129-fb90c407` stopped before any traffic (false-positive concurrency gate; caffeinate wrapper); A5 `a5-20261129-dfb9a977` stopped at g0m1.changeover (A5 flag-check defect, no g0m1 traffic, `8ceb5b1`) → X2-A6. **Host cleanup:** campaign.close stopped the vLLM server and reverted hygiene (verified 2026-11-30 17:52 EST: no `vllm serve`, no GPU compute process, hygiene `not applied`) |
| X2-A4 (G0 wired transport) | ✅ FROZEN 2026-11-29 (`babfd44`, token `x2_amend_a4`): loader overlay `backend_url` → `http://10.10.10.2:8000` for x2-g0-* only, fail-closed |
| X2-A5 (owner stage pre-authorization) | ✅ FROZEN 2026-11-29 (token `x2_amend_a5`; draft `8ea81b7`): operational amendment (`docs/PROTOCOL_X2_AMENDMENT_A5.md`, `scripts/x2_a5.py`): a sealed one-time authorization manifest replaces the per-stage TTY "yes"; frozen drivers unchanged (equivalence tests); no retries, no interim looks; 33 offline tests. Live use needs an owner-sealed campaign manifest |
| X2-A6 (A5 changeover-check correction) | ✅ FROZEN 2026-11-30 (token `x2_amend_a6`): `docs/PROTOCOL_X2_AMENDMENT_A6.md`, `scripts/x2_a6.py` = A5 + (1) changeover flags = template shared flags + platform EXTRA, (2) scope g0m1 alone once g0m0 complete, (3) A6 identity; A5 unchanged; 41 offline tests |
| X2 cross-platform analysis | ✅ 2026-11-30 (owner "Final Analysis Authorization"): spec verified + outcome-blind evidence audit PASS (`d816c19`, before any outcome access); frozen `x2_analysis.py` run unchanged → **NOT REPLICATED AT THIS POWER** (H1 0/4: X2a ratios 1.075–1.079, 95 % CIs exclude 1.25; H2 4/4, H3 4/4, H4 4/4). Descriptive: gateway queue carries 83–93 % of the added TTFT; effect homogeneous across model × GPU. `reports/x2/final/` (FINAL_EVIDENCE_AUDIT, FINAL_STATISTICAL_ANALYSIS, PAPER_RESULTS_DISCUSSION, tables, figures, PROVENANCE_SHA256) |
| X2 research closeout | ✅ 2026-11-30 (`reports/x2/final/FINAL_CLOSEOUT.md`): **off-machine backup VERIFIED** (external SSD, 12,657 files / 601 MB, SHA-256 equal; drive unencrypted: owner); **AWS** inventory + cost audit (NAT + EIP idle $1.20/day) + targeted 3-resource removal plan with rollback (`docs/X2_AWS_CLOSEOUT_COST_AUDIT.md`), **not executed**; **v5 vs X2** operating point (same load and slot demand; arrival law differs; the "moderate load" claim withdrawn); final review D1–D3 documented before the drafts were revised; **2026-11-30 D1 executed:** NAT + EIP + route removed via the reviewed targeted plan and verified (saves $1.20/day; remaining ≈ $0.78/month); D2 encryption owner-only; D3/D4 not authorized; D6 follow-up documented only. **CLOSED** |
| X2 manuscript | ✅ 2026-11-30: `paper/` (IEEE LaTeX, 12 pp. incl. references, compiled with tectonic). Figures and tables are generated from frozen outputs (`paper/scripts/make_assets.py`); 29 verified references; `paper/CLAIM_EVIDENCE_MATRIX.md`; owner TODOs: authors, acknowledgments and disclosure, archive DOI (ADR-X2-PAPER) |
| X2 manuscript, major revision | ✅ 2026-12-01: `paper/` revised (13 pp. incl. references, about 11.3 body). Reframed as C1–C3 + M; single rounding from full-precision frozen JSON; nominal vs realized load resolved; equivalence wording; RQ overlap and table layout fixed; 39 verified references; anonymized for review; `paper/REVISION_REPORT.md`, `paper/REVIEWER_SELF_ASSESSMENT.md` (ADR-X2-PAPER-R1) |
| X2 manuscript, submission readiness | ✅ 2026-12-01: replication framing corrected (title "Evaluation"; A2 estimand difference stated throughout; frozen verdict unchanged); C1–C4 with positioning table; full-length `paper/main.pdf` (14 pp.) plus submission version `paper/submission.pdf` (main text ≤ 10 pp. before references); three-reviewer assessment; no venue compliance claimed (ADR-X2-PAPER-R2) |

## Verification (last pass, 2026-11-30)
`uv run pytest -q` → 769 passed, 1 skipped (opt-in real-GPU, 2026-11-30 closeout); `ruff` + `mypy` clean;
`terraform fmt/validate/test` green (2026-11-27). Pins v5/X2/A2/A3/X1/A1/A4/A5/A6 match (2026-11-30).
