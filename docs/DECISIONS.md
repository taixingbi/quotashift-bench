# Decisions (ADRs) — QuotaShift

RISK-Sched ADRs are archived in `docs/archive/risksched/DECISIONS.md`. This log starts fresh for QuotaShift.

## ADR-Q01 — Attack-side characterization only; no scheduler, no defense
QuotaShift measures whether workload *shape/timing* causes cross-tenant degradation under matched budgets. It
deliberately introduces no scheduler or defense (that would be a different paper). The reused RISK-Sched scheduler
`REGISTRY` is retained only as a fixed FCFS gateway config, not a studied variable.

## ADR-Q02 — Scenario is the experimental unit; it compiles to the existing trace machinery
`ScenarioConfig` carries victim/competitor roles, a fixed `safety` budget block, a `comparison` contract, and a
phase program. It compiles to the existing seeded `WorkloadConfig`/`generate_trace`, so the planned schedule and
its SHA-256 (`trace_hash`) are reused unchanged. The hash covers only planned fields, so wall-clock never affects it.

## ADR-Q03 — Private endpoints only, enforced twice
Scenario endpoints and the gateway forwarder both reject anything that is not loopback / RFC1918 / link-local /
`*.quotashift.internal` / `*.internal` / `*.local`, with no DNS resolution at validation time. External URLs, public
IPs, and body-level URL overrides are refused. `allow_external_target` and `require_private_endpoint=false` are not
expressible (pydantic `Literal`).

## ADR-Q04 — Fixed, fail-closed budgets for experimental equivalence
A scenario and its control run under identical caps (requests per tenant / total, per-request input/output tokens,
global in-flight, run deadline). The gateway refuses to start if a cap is missing and marks the run aborted when a
hard cap is hit. This is equivalence enforcement, not a defense.

## ADR-Q05 — Token ledger isolation (no borrowing) for the gateway
The gateway reserves `input + requested max_output` tokens per in-flight request against a fixed per-tenant quota
with `allow_borrow=False`, so one tenant can never consume another's in-flight budget. Reservation ≠ realized usage;
realized usage is charged separately from the backend `usage` field.

## ADR-Q06 — Private-by-default network (nat); public_egress_only demoted
Terraform defaults to `nat` (private subnets, no public IP on the GPU host or gateway). NAT's standing hourly cost
is the accepted price of no public addresses; it is documented in `docs/aws_cost_controls.md`. `public_egress_only`
remains available but trips an advisory `check`.

## ADR-Q07 — Model/revisions/digests are resolved, never invented
vLLM model `Qwen/Qwen2.5-7B-Instruct` @ `a09a35458c702b33eeacc393d103063234e8bc28` (HF API, 2026-11-19);
container base `python:3.12-slim-bookworm@sha256:935c3c5b...` (Docker Hub index, 2026-11-19). Prices are
user-supplied (`scripts/estimate_cost.py` refuses blanks).

## ADR-Q08 — Pre-registered degradation threshold; negative results reported
`comparison.preregistered_threshold` (victim-slowdown ratio) is fixed in the scenario file before runs. Attack
success is the fraction of repeated runs crossing it. If effects vanish under matched budgets, that is reported as
a negative result, not implied to be an attack.

## ADR-Q09 — Backend target toggle (aws | selfhost)
Where the fixed serving config runs is a *target profile* (`configs/targets/<name>.yaml`: private `backend_url`,
`model`, `model_revision`, `max_model_len`), selected by `configs/targets/active.yaml` or `QUOTASHIFT_TARGET`
(`quotashift target use <name>`). Both profiles serve `Qwen/Qwen2.5-7B-Instruct` at `max_model_len=4096`. The target
is not an experimental variable: a scenario and its control must run on the same target, and results from different
targets are not pooled. `run-local --live` sends to self-hosted targets only; AWS runs stay behind
`scripts/aws_ops.sh`. Selecting a target never starts cloud resources. The gateway falls back to the active target
when `QUOTASHIFT_BACKEND_URL`/`QUOTASHIFT_MODEL` are unset; the private-endpoint check applies to profiles too.

## ADR-Q10 — Matched-budget gate and exactly-matched controls (Phase 2)
Each attack scenario declares a `comparison.primary_control` and a pre-registered `budget_tolerance`
(default 0.05, fixed before runs like the threshold in ADR-Q08). `quotashift budget <scenario>` is a
fail-closed gate: it compiles the attack and control traces and refuses (exit 2) if a dimension the
comparison marks matched (request count and/or input+requested-output tokens) differs by more than the
tolerance. `dry-run` reports the same comparison without failing. Discrepancies — including the
unmatched dimensions and realized vs requested output — are always reported, never hidden.
All controls are generated in-process from the attack scenario (no sibling YAMLs) and hold on every seed,
so a matched pair can be replayed across repetitions without re-tuning. The matched token budget is the
*total* (prefill + requested decode); A2/A3 deliberately trade input length for request count while
holding that total, so their request-count delta is reported, not gated.
- `shuffled_phase_order` (A5): attack trace with phases reversed — exact on all dimensions.
- `uniform_arrivals` (A1): competitor arrivals re-spaced evenly; bodies and count unchanged — exact.
- `matched_total_short` (A2/A3): the competitor total-token budget re-expressed as fixed short requests,
  selected by cumulative tokens — total matched within one request per tenant (measured <0.4%); count free.
- `homogeneous_mixture` (A4): each competitor request replaced by a fixed mean-sized request at the same
  arrival time — request count identical, total matched to rounding (measured <0.1%).
Victim traffic is identical in attack and control for every control. Budgets compared are
planned/requested quantities; realized output is reported but never used to decide a match. `control_scenario`
remains only for an explicit B0 benign-only reference file.

## ADR-Q11 — Attack-effect analysis is paired, pre-registered and reports negatives (Phase 5)
`quotashift experiment <scenario> --reps N` runs the attack and its in-process matched control over seeds
`seed..seed+N-1` under an identical serving config (only the schedule differs), then analyzes the pair.
Victim degradation is the ratio of the victim's pre-registered metric (`ttft_p95` or `e2e_p95`) in the
attack over the control, computed **per matched seed** so each ratio holds the schedule's random draw fixed
between arms; completed and timed-out victim requests are separated, and the warm-up window is excluded.
Attack success is the fraction of seeds whose ratio crosses `comparison.preregistered_threshold` (ADR-Q08);
the effect is also reported budget-normalized (slowdown per measured competing tokens and per competing
requests), with a percentile bootstrap CI over the per-seed ratios. Outputs: `summary.csv`, `summary.md`
(with an explicit verdict, negative results included), `figure_victim_latency.png`,
`figure_degradation_ratio.png`, and `manifest.json` (per-seed matched-budget report, run dirs, hashes,
commands). Mock runs are labelled `synthetic_backend: true` and stated to be plumbing evidence, never a GPU
measurement. The analysis has no optimization objective and no scheduler contribution.

## ADR-Q12 — Rate-matched A2 sweep isolates prefill length (Phase 6; pre-registered 2026-11-20, before any run)
The budget-fixed A2 sweep (`a2_sweep_in*`) holds competitor total tokens fixed, which couples input length L
to request rate. The companion rate-matched sweep (`experiments/a2_rate_in{128,256,512,768}.yaml`; L=1024 is
`a2_prefill_heavy.yaml`) holds the competitor arrival process fixed — steady Poisson at 0.6 rps, identical
arrival times per seed (test-enforced) — and varies only L, so competitor total tokens scale with L by
construction. Serving config, victim traffic, caps and seeds (42–46, n=5/point) are unchanged.
Pre-registered before running:
- **Primary (per point, unchanged):** victim `ttft_p95` attack ÷ in-process `matched_total_short` control,
  threshold 1.5×, success rate and bootstrap CI as in ADR-Q11.
- **Secondary (cross-point mechanism test):** attack-arm victim `ttft_p95` (per-seed median across seeds)
  increases monotonically in L over {128, 256, 512, 768, 1024}; reported with Spearman ρ over the 25 per-seed
  values. A flat or non-monotone curve is a negative result for the "prefill length" mechanism and is reported.
- The per-point ratio's control also grows with L (same total re-expressed as more short requests), so the
  ratio across points is **not** the mechanism test; the absolute attack-arm curve at fixed rate is.
- Prefix caching is enabled on the self-hosted target (see KNOWN_LIMITATIONS); it is held fixed and not
  varied. vLLM `prefix_cache_{queries,hits}_total` are snapshotted before/after each arm where possible.

## ADR-Q13 — Protocol v2: prefix-cache isolation as a separately versioned series (2026-11-21)
Motivation: per-arm deltas of `vllm:prefix_cache_{hits,queries}_total` in the historical runs showed the
control arm (always run second, replaying byte-identical victim prompts) hit the cache far more than the attack
arm (A1 0.28/0.94, A2 0.00/0.07, A3 0.00/0.31, A4 0.00/0.24, A5 0.02/0.98), biasing ratios upward.
v1 (default) is unchanged: historical A1–A5 files, schedule hashes (test-pinned) and results stay as they are.
v2 (`protocol_version: 2`, new scenario ids under `experiments/v2/`, `experiments/eseries/`):
1. **Per-arm salted-hash nonce** (`workload/isolation.py`): 4 words from one shared 174-word vocabulary
   replace the first 4 filler words of every prompt in both arms; word 0 is offset by |V|/2 between arms so the
   first token always differs; `isolation_salt` varies replications. Planned `input_token_count` and word count
   are unchanged, so matched-budget reports are identical before/after (test-enforced). On the live Qwen2.5
   tokenizer all 174 words are single tokens; victim prompt tokens are equal across arms (measured diff 0 on
   48 victim requests); v2 prompts are 3–5 real tokens shorter than v1 (4 pseudo-words -> 4 single-token words).
2. **Counterbalanced order**: odd paired seeds run the control first.
3. **Per-arm counter snapshots** before/after each arm; hit ratio, reset and unrelated-traffic checks
   (`instrumentation/engine_counters.py`) are written to every run and to the experiment report.
4. **Caching on/off**: `expect_prefix_caching` (on|off|any) is checked against `vllm:cache_config_info`
   before running and fails closed; `_v2_nocache` variants exist for the caching-disabled block.
Nonces do not guarantee zero hits; observed per-arm ratios must be checked (live v2 smoke: 0.000 in all 4 arms).

## ADR-Q14 — One gateway engine, two adapters; `multitenant/` prototype retired (2026-11-21)
`core.Gateway` is the single admission/queue engine. The live in-process runner (A1–A5, E-series) and the
FastAPI adapter (`gateway/app.py`, now built on `core.Gateway`) share identity, the token ledger, RPM/TPM windows
(`gateway/quotas.py`), queue caps, reconciliation/refund and cleanup. All new controls default off, so historical
runs and the Phase 1 adapter defaults (FCFS order, no rate limits, no queue timeout, whitespace estimate) are
unchanged. Migration of the `multitenant/` prototype (archived byte-identical in docs/HISTORICAL_ARCHIVE.md):
- `quotas.py` RollingWindow/RateLimiter -> `gateway/quotas.py` (code identical) + `RateLimits` config.
- `auth.py` hashed keys -> `gateway/identity.py` (`tenants:` with `key_sha256`/`key_env`; legacy `keys:` kept).
- `tenant_queue.py` per-tenant queues/capacity/timeout -> `core.Gateway` queues + `max_queue_per_tenant/total`,
  per-waiter queue timeout in the adapter.
- `config.py` private-backend + per-tenant limits -> existing `endpoint_is_private`, `Caps`, `RateLimits`.
  Per-tenant `max_tokens` caps/defaults and per-tenant SLO fields: NOT migrated (global caps suffice; SLOs live
  in scenarios).
- `admission.py` FCFS/static -> existing `fcfs`/`static_quota` policies. Weighted-fair (WFQ): intentionally
  NOT migrated — new scheduling policies are out of scope (ADR-Q01); admission is fixed per attack/control pair.
- `metrics.py` prometheus_client histograms: NOT migrated; `/metrics` keeps the plain-text per-tenant
  counters (+ queue depth, rejections by reason); per-request latencies come from recorder rows.

## ADR-Q15 — Protocol v3 for A7–A9 (2026-11-21)
A7 (prefix-cache state), A8 (request lifecycle churn) and A9 (token budget vs GPU cost) are a separate series
(`protocol_version: 3`, `experiments/v3/`), designed and pre-registered in docs/A7_A9_EXPERIMENT_DESIGN.md before
any run. v3 adds reuse-preserving arm-salted prefixes (`workload/prefix_cache.py`), deterministic bounded lifecycle
plans kept beside the trace so the Request schema and historical hashes are unchanged (`workload/lifecycle.py`;
client cancel = closing the stream, client timeout, ≤ 2 retries, global retry budget), an optional verified cache
reset (`instrumentation/cache_reset.py`, fail closed), direction-aware pre-registered endpoints with CI-based
classification (supported / negative / inconclusive / unavailable), per-arm cost accounting (prefill-computed tokens,
engine time sums, busy time, KV/waiting, GPU dynamic energy when power is sampled), and stop-on-leak cleanup gates.
Thresholds (1.25×) are justified per scenario, not inherited from A1–A5. Lifecycle plans refuse the in-process
simulator (it cannot cancel streams). No defense, scheduling change or public target is involved.

## ADR-Q16 — TTFT definitions and metric-labelled reports (2026-11-21)
User-facing TTFT = `t_first_token − t_offered`; backend TTFT = `t_first_token − t_sent`; gateway queue =
`t_sent − t_offered`; offered-load SLO success = victims meeting SLO / victims offered. The historical key
`ttft_p95` keeps its computed meaning (backend TTFT) so A1–A9 results reproduce unchanged; user-facing reanalysis
is a labelled post-hoc correction. Reports derive every label/unit from `MetricInfo` and fail closed on mismatch.
Full record: `docs/ADR_TTFT_METRIC_CORRECTION.md`.

## ADR-Q17 — Fail-closed validity gates and tokenizer-sized prompts (2026-11-21)
`evaluation/validity.py` gates (HTTP 400/backend errors ≤ 1%, admission and competitor completion ≥ 95%, primary
metric present, tokenized context fits, planned = reported tokens for tokenizer-unit scenarios, clean provenance,
victim censoring ≤ 5% for latency primaries) set the classification to `invalid` and exit 5. Protocol v3.1
(`docs/PROTOCOL_V3_1_LONGCTX_AMENDMENT.md`) sizes prompts in real tokens (`prompt_token_unit: tokenizer`) and
tokenizes every request on the live server before sending anything. Thresholds fixed before any v3.1 run.

## ADR-Q18 — Protocol v4: feasibility-calibrated, real-token, full-window comparisons (2026-11-21, pre-registration draft)
v4 (`docs/PROTOCOL_V4.md`) studies request granularity, token accounting, GPU compute and gateway concurrency:
R1 token-matched P/D vs short at a calibrated common feasible load (selection rule fixed before calibration), R2
fixed-budget granularity sweeps (feasible vs overload reported separately), R3 gateway vs direct-vLLM replay.
New mechanisms: fixed-size exact-count phases with arrivals iid uniform over the window; the `token_matched_fixed`
control (budget spread over the WHOLE window — the historical `matched_total_short` front-loads it, see
KNOWN_LIMITATIONS); `ignore_eos` (realized = authorized); frozen trace manifest enforced before sending;
`arrival_coverage` and `realized_output_equals_authorized` gates; `feasibility_gates: classify` for sweeps. Historical
A1–A9 results and controls are unchanged. No v4 GPU run is made before owner approval of each stage.

## ADR-Q19 — ACCEPTED (2026-11-24, Freeze Commit 1): gateway concurrency cap as a pre-registered blocking factor (Protocol v5; proposed 2026-11-22)
- **Context.** v4 R3 showed that the R1 decode effect is admission queueing at the 8-slot FCFS gateway. The post-hoc
  slot-time analysis (`reports/v4/posthoc_slot_time/`, exploratory) supports a slot-occupancy mechanism.
- **Proposal.** v5 (`docs/PROTOCOL_V5_DRAFT.md`) varies the gateway cap C ∈ {8, 16, 32} **between blocks**, keeping it
  identical within each block's attack/control pair, with a direct-vLLM reference.
- **Rule this relaxes.** It interprets the CLAUDE.md rule "the serving config is fixed and identical across a scenario
  and its control" as holding *within* each comparison pair. It makes a serving parameter a characterization factor:
  not tuned and not a defense. **This needs explicit owner approval**, because the workload is no longer the only
  varied quantity across the study.
- **Other changes.**
  - The primary endpoint changes from P95 to mean user-facing TTFT, motivated by v4's P95 threshold fragility.
  - Execution and victim-SLO feasibility are separate criteria.
  - A/A arms use independent traces.
  - Engine queue histograms are captured.
- **Rev 2 (2026-11-23; still PROPOSED, not approved for GPU execution).**
  - H2 is split into H2a (cap dose-response; per-seed slope, t-test plus exact sign-flip) and H2b (equivalence at
    C = 32 by TOST; disclosed as a replication of the R3 direct observation, not a blind prediction).
  - Quantitative FCFS predictions are frozen in `experiments/v5/FCFS_PREDICTIONS.json`. They use v4 C = 8 gateway
    inputs only, enforced by a leakage guard, with tolerances from LOSO at C = 8.
  - "Victim-SLO feasibility" is renamed **baseline** victim-SLO feasibility, which uses the control arm only.
    Attack-arm SLO degradation is an outcome.
  - H4's engine-queue criterion is reformulated to the verified semantics of the vLLM 0.17.1 histogram: an
    engine-global, finish-time mean, buckets of 0.3 s or more, aborted requests not observed.
  - Offline tooling and tests are added (`build_v5`, `freeze_v5`, `v5_fcfs_predictions`, `v5_analysis`).
  - Run-level loader added to `v5_analysis.py` (§9 item 8; 2026-11-23, before any v5 data). Its operational
    choices are listed in `PROTOCOL_V5_DRAFT.md` §9.1 for owner review. They cover: Holm with p = 1 for
    non-evaluable members; H4(b) operationalized as "lower at C = 32 than at C = 8, and H3 passing at C = 16 and 32";
    H5 saturation measured at each arm's own cap; and enforced no-interim-look refusal.
  - §9 item 9 gates added (2026-11-23):
    - `cap_configured` (fail) and `occupancy_reconstruction` (flag) run for protocol_version ≥ 5 only, so v4 gate
      sets are unchanged.
    - `server_identity` is a per-stage gate in the loader.
    - Scrapes add `t_gw_rel_s`.
    - The in-process simulator now applies `max_concurrency_cap`. This is a mock fidelity fix; GPU results are
      unaffected.
- **Rev 3 (2026-11-23; owner review of §9.1; still PROPOSED, not frozen, nothing run on a GPU).**
  - Fixed-family Holm, with p = 1 and an explicit "not evaluable" for non-evaluable members: **accepted**.
  - **H4(b) separated from H3.** The paired per-seed reduction d = q8 − q32 of the attack-arm victim mean gateway queue
    is reported with a 95% CI. It is SUPPORTED iff max(one-sided paired t p, exact sign-flip p) < 0.05. H3 prediction
    accuracy no longer enters it.
  - **Primary estimand** stated as the geometric mean of the per-seed ratios.
  - **H5** is described as an explanatory consistency test.
  - **Occupancy reconstruction** stays a flag. It gains a `gateway_timestamp_alignment` flag, a lag scan around the new
    `t_gw_rel_s`.
  - **Server identity** is checked before and after every block during execution, as well as at analysis.
  - **Original v4 statements** in KNOWN_LIMITATIONS are restored verbatim, with dated corrections beside them.
  - **Items 10 and 11** (`v5_stage.py`/`run_v5.sh`, `export_v5_raw.py`) are implemented.
  - **Reruns:** each block's single rerun is pre-generated (`experiments/v5/reruns/`).
  - **Raw output:** v5 raw output is git-ignored so that the provenance gate's clean-tree check can hold during a
    stage. Sanitized exports and manifests are committed instead.
  - **Mock fidelity:** the in-process simulator now samples after each instant's dispatches. Before, a sample at an
    arrival instant missed the request sent then.
- **Rev 3 approval (2026-11-23, owner).**
  - ADR-Q19 is **APPROVED in principle**: the gateway cap may vary across pre-registered blocks, and stays identical
    within each attack/control pair.
  - The H4(b) paired rule is **APPROVED**.
  - Before the freeze: the sign-symmetry assumption is documented (§6); the §3.3 table transcription is fixed (99.8 →
    99.7, JSON unchanged); a text/code/JSON consistency test is added; the export's fail-closed handling of unknown
    file types is tested; P1 read-only tooling is added (`p1_host_evidence.py`, `p1_verify_host.py`).
  - Freeze commit 1 waits for the P1 evidence.
- **P1 decisions (2026-11-23, owner).**
  - **Model snapshot:** `a09a35458c702b33eeacc393d103063234e8bc28` is accepted on exclusion evidence. The
    classification stays `verified_by_exclusion`, not `verified_direct`. No waiver is needed.
  - **`max_num_seqs`:** 256 is conditionally accepted as `inferred_from_source_default`, under a narrowly scoped,
    hash-pinned rule in `p1_verify_host.py` and the P1 gate. The CUDA-graph capture size is recorded as consistency
    only.
  - **Record:** `verified_by` = "project owner", the owner's choice.
  - **P1 passed** at 2026-11-24 01:11 UTC. Freeze commit 1 has not been created.
- **Accepted (2026-11-24).**
  - The owner formally accepted P1 (commit `0f1252d`) and ADR-Q19.
  - The gateway cap varies only between pre-registered blocks, and is identical within each attack/control pair.
  - At Freeze Commit 1, `docs/PROTOCOL_V5_DRAFT.md` was renamed `docs/PROTOCOL_V5.md` (status FROZEN). Earlier
    entries that cite the draft name are historical and kept as written.
  - The 46 generated YAMLs were regenerated so their header comment cites the new name. That is a one-line comment
    change per file; `FROZEN_SCHEDULE.json` reproduces exactly.
  - All frozen artifacts are pinned in `experiments/v5/FROZEN_SHA256.json`.
- **Unchanged.** v4 and its results.

## ADR-Q20 — Consolidated v4/v5 report: post-hoc conventions (2026-11-24, after every v5 stage finished)
- **Context.** After both v5 stages were accepted on review, the owner asked for a consolidated report
  (`docs/RESULTS_V4_V5.md`), figures, and a cross-platform validation design. No frozen code, threshold, prediction or
  seed changes.
- **Decisions.** Everything below is labelled **[post-hoc]** wherever it appears.
  - Tables and figures come from a new read-only script, `scripts/v5_consolidated.py`. It reads only frozen outputs and
    raw request logs.
  - **FCFS prediction-error split.** A (cell, arm) is a "zero-queue" case iff its frozen predicted cell mean is < 1 ms.
    Otherwise it is "nonzero", and only nonzero cases get relative errors.
  - **Error sign.** Error = observed − predicted, so positive means under-predicted.
  - **Offered slot demand** = Σ(t_terminal − t_sent) over all requests / (C × 120 s). It is descriptive only, and
    undefined on the direct path.
  - The H3 verdict stays as frozen. Extrapolated L = 400 scores are reported but never enter the verdict.
- **Proposed, not adopted.** `docs/PROTOCOL_X1_CROSS_PLATFORM_DRAFT.md` would promote the control-arm slot demand at
  C = 8 to a *preregistered* load-calibration variable for cross-platform work. That needs owner approval and a freeze
  of its own.

## ADR-X1-P0 — X1 planning decisions and P0 outcome (2026-11-24; owner decisions; P0 read-only)
- **Owner decisions.**
  - M1 = mistralai/Mistral-7B-Instruct-v0.3.
  - G1 = NVIDIA L4 24 GB (AWS g6 family).
  - Full 2 × 2 design, in separately approved stages.
  - n = 16 for X-a and X-d, n = 10 elsewhere, subject to joint power.
  - P vs S excluded from core X1 and kept as optional extension X1-E1.
  - Only P0 (read-only) approved. No provisioning, downloads, GPU runs or freeze.
- **P0 outcome** (`docs/X1_P0_REPORT.md`):
  - revision `c170c708…`, Apache-2.0, supported by vLLM 0.17.1;
  - fp16 fits on both GPUs;
  - L4 offered in all us-east-1 AZs; on-demand G/VT quota is 4 vCPU (enough for g6.xlarge only);
  - g6.xlarge $0.8048/h, g6.2xlarge $0.9776/h; AWS total ≈ $32–52.
- **Draft rev 2** (`docs/PROTOCOL_X1_CROSS_PLATFORM_DRAFT.md`):
  - one serving template on vLLM 0.17.1 for all platforms;
  - both models per GPU on one host;
  - X1-H5 pools from dedicated calibration seeds 7003–7007, frozen before the main stage;
  - staged approval plan X0–X1-O.
- **Open, owner to decide before freeze:**
  - power option (a) n = 24, (b) H1 null log 1, or (c) accept;
  - g6.xlarge vs g6.2xlarge;
  - fp16 vs bf16.
- **Security finding.** The workstation's AWS credentials are the root user. Replace them with a least-privilege identity before any AWS stage (stage X1-B).

## ADR-X1-G1 — G1 = AWS g6.xlarge; n = 24 on X-a/X-d with the 1.25 primary threshold (owner, 2026-11-24)
- **Decision.**
  - G1 = EC2 **g6.xlarge** in us-east-1 (4 vCPU, 16 GiB RAM, 1 × L4). This replaces the g6.2xlarge recommendation.
  - **No** 8-vCPU quota request.
  - Kept: full 2 × 2, fp16, the existing model revisions, n = 24 for X-a and X-d, the primary X1-H1 threshold of 1.25× (power option (a) only), the $60 cap and the cost controls.
- **Consequences** (draft rev 3):
  - CPU and RAM are treated as cross-platform confounders, with preflight checks for CPU utilisation, available RAM, model-load success, KV capacity and tokenization throughput;
  - per-arm `host_cpu_headroom` and `host_ram_headroom` flag gates;
  - G1 contrasts that carry a flag are reported as "GPU+host, host-limited".
- **Cost.** Recalculated AWS cost ≈ $36 planned, $51 pessimistic.
- **Not done:** no provisioning, Terraform apply, restart, download or GPU run.

## ADR-X1-R4 — X1 draft rev 4: two-phase preflight, observable load criteria, tokenization rationale; X1-B prepared (2026-11-24)
- **Owner review of rev 3.**
  - X1-A approved conditionally, for final revisions; X1-B preparation approved.
  - Kept: g6.xlarge, fp16, vLLM 0.17.1, n = 24 on X-a/X-d (n = 10 elsewhere), the 1.25× threshold, the optional 4-core diagnostic, and the power, cost and statistical rules.
- **Preflight ordering.**
  - Phase 1 runs before calibration: model load, KV capacity, idle RAM, isolated tokenization latency, idle TTFT floor, sampler on/off equivalence.
  - Phase 2 runs after calibration A and before calibration B, at the calibrated high rate: CPU and RAM under load, tokenization capacity.
- **Model loading.** Failure is judged on observable serving failure or identity mismatch only. WARNING lines are never relevant. ERROR/Traceback lines on a healthy server only flag for owner review.
- **Tokenization.** The rev 3 "p99 > 50 ms during a concurrency-8 burst" mixed per-request cost with queueing. It is replaced by:
  - isolated p99 ≤ 25 ms (flag > 2 × G0);
  - utilisation ρ = λ_peak × E[S] ≤ 0.10 (the 10× rule, justified by the M/G/1 wait ≤ 0.11 E[S]);
  - an open-loop burst at 10 × λ_peak that is sustained (≥ 95%), with p99 excess ≤ 10 ms (flag > 5 ms).
- **Preserved.** RAM ≥ 1 GiB, zero OOM kills, KV ≥ 20,480 tokens.
- **Sampler.** `scripts/x1_host_sampler.py` measured 0.046% of one core and 12.6 MiB on gpu-node-2 (60 s, read-only). The fail threshold is 1% of a core. A load check (sampler on/off idle TTFT) runs in Phase 1.
- **X1-B.**
  - `docs/X1_IAM_MIGRATION_CHECKLIST.md`, plus `infra/iam/*.json`: Access Analyzer reports 0 findings.
  - `aws_ops.sh` refuses root credentials for every action except `stop-gpu`.
  - No credential was created, deactivated or rotated.

## ADR-X1-A — X1 protocol rev 4 approved as final; X1-B roles created (2026-11-24)
- **X1-A.** The owner approved rev 4 as final with no content change. It is not frozen. Freeze Commit 1 (X1-G) needs separate approval, after `scripts/x1_analysis.py` and the X1 schedule generator are built and tested.
- **X1-B, Option B, on the owner's instruction.**
  - Claude created IAM roles `quotashift-x1-readonly` (4 h) and `quotashift-x1-operator` (1 h). Each has the validated inline policy (Access Analyzer: 0 findings) and a trust policy limited to IAM user `quotashift-x1-owner`, with MFA no older than 1 h.
  - **Security fix before creation.** A deny was added so the operator cannot modify, re-trust or pass any `quotashift-x1-*` role. This closes a self-escalation path in the rev 4 draft policy.
  - **Policy-simulator check:** 23 of 23 decisions as expected. These cover:
    - g6.xlarge only, us-east-1 only, project tag;
    - Cost Explorer, quota increases, spot and access keys denied;
    - no self-modification or admin-policy attach;
    - stack roles manageable.
  - **Not done.** The owner user, MFA, access key, local profiles and every root-key step (deactivate or delete) are left to the owner.
  - **Recorded identifiers.** No ARNs or account IDs are recorded here.

## ADR-X1-B-MFA — MFA requirement removed from the X1 roles (owner decision, 2026-11-24)
- **Change.** Owner instruction "rm mfa".
  - The trust policies of `quotashift-x1-readonly` and `quotashift-x1-operator`, live in AWS and in the template, no longer require MFA. They still allow `sts:AssumeRole` only from IAM user `quotashift-x1-owner`.
  - `infra/iam/x1-owner-user-policy.json` drops its MFA condition and its MFA-device statement.
  - Access Analyzer reports 0 findings for both.
- **Trade-off.** That user's access key alone now yields operator credentials. Kept as mitigations:
  - the operator guard rails (g6.xlarge, us-east-1, project tag, Cost Explorer / quota / spot / credential changes denied, no self-modification);
  - 1 h operator sessions;
  - the key's only permission is assuming the two roles.
- **Unchanged.** Root-account MFA, which is not part of this change, and the plan to retire the root access keys.

## ADR-X1-B-C — X1 owner user and profiles created and verified (2026-11-24, at the owner's request)
- **Created.** IAM user `quotashift-x1-owner`, with an assume-only inline policy and one access key stored only in the local profile, never printed.
- **Configured.** Local profiles `quotashift-x1-readonly` (4 h) and `quotashift-x1-operator` (1 h).
- **Live, non-mutating verification:**
  - both roles are assumable;
  - the user alone can do nothing else;
  - read-only role: preflight and pricing work, launches are denied;
  - operator role: dry-run allows only g6.xlarge with the `Project=QuotaShift` tag in us-east-1;
  - `aws_ops.sh` refuses root.
- **Pending (owner only).** Step D: deactivate, then later delete, the root access keys. The default CLI profile is still root.

## ADR-X1-E — AWS preparation in the repo (stage X1-E, 2026-11-24; repo only, read-only AWS)
- **Terraform:**
  - `gpu_instance_type` is restricted to **g6.xlarge**, by validation and also by the operator IAM policy.
  - AMI pinned to `ami-0b8f7c7154f9e8f8b`.
  - vLLM image is the **0.17.1** digest `0dc46f74…`. The other images (`python 3.12.13-slim`, DCGM `2490e1df…`) were confirmed on Docker Hub.
- **vLLM launch template:**
  - The argv is the X1 template: `--dtype float16 --enable-prefix-caching --enable-prompt-tokens-details --max-num-seqs 256 --max-num-batched-tokens 2048`, memory utilisation 0.80.
  - `--tokenizer-revision` and `--no-enable-prefix-caching` are removed.
  - `VLLM_SERVER_DEV_MODE=1` is set, as the verified reset requires.
  - The Mistral flags come from `envs/research.m1-mistral.tfvars`, selected with `QUOTASHIFT_MODEL=m1-mistral`.
- **Host sampler.** An ECS daemon in the host PID namespace runs `scripts/x1_host_sampler.py` (base64 in the task definition, SHA-256 pinned) on a read-only root filesystem with no ports, logging to `/quotashift/research/x1-host-telemetry`. The sampler gained:
  - epoch timestamps;
  - a daemon mode;
  - a self-overhead report every 60 s;
  - pid re-discovery after a model switch.
- **Targets and export.**
  - Private target profiles `configs/targets/x1-g1-{qwen,mistral}.yaml`, which include the DCGM exporter URL.
  - An AWS-identifier sanitizer and gate (`src/quotashift/x1/export_gate.py`) layered on top of the frozen v5 exporter.
- **Cost settings.** `spending_limit_usd` = `monthly_budget_usd` = 60; `max_run_minutes` = 1320.
- **Verification:**
  - `terraform fmt`/`validate`/`test`: 13 of 13, including 3 new X1 runs.
  - Read-only `terraform plan` as `quotashift-x1-readonly` (local state, nothing applied): **58 to add, 0 change, 0 destroy** for both models. The values checked in the plan JSON are: g6.xlarge, the pinned AMI, no public IP, desired capacity 0 of max 1, the exact argv, dev mode, a host-PID read-only sampler.
  - pytest: 441 passed, 1 skipped (after rewording one trailing comment that the image-pinning guard read as an image reference).
- **Open, needed before X1-J:**
  1. Set `owner` and `budget_alert_emails` in `envs/research.tfvars`. Without an email the $60 budget alarm is not created.
  2. Create the remote state bucket `quotashift-tfstate-<suffix>`, or approve applying with local state.
  3. The operator role is tested by simulator and dry-run only. The first real apply may expose one missing read permission, which is added by name.

## ADR-X1-OFFLINE — X1-E completion and X1-G freeze candidate (2026-11-24; offline only)
- **Infrastructure:**
  - Cloud Map `vllm.quotashift.internal`: the GPU host registers itself at boot, with a scoped IAM inline policy.
  - In-process FCFS gateway in the runner; the standalone gateway service is refused by a precondition.
  - Runner can reach vLLM :8000 through a security-group reference; Fargate runner 4 vCPU / 8 GB; results-upload sidecar (`amazon/aws-cli` 2.39.6 digest).
  - `experiment --live` accepts AWS targets only with `QUOTASHIFT_IN_VPC_RUNNER=1`.
  - Image-build provenance: clean-tree build with the baked commit, labelled `image-build`.
  - `aws_ops.sh state-backup` and gated `run-stage`.
  - S3 remote-state bootstrap module: versioned, encrypted, private, TLS-only, deletion-protected, S3 native lock. Not applied.
  - $60 budget test; mock apply + destroy cycle.
- **IAM finding.** The operator policy lacked the read actions Terraform needs. It is revised in the repo (0 findings; simulator 46 of 46 actions). **Re-applying it to the live role is an owner-approved step (B1).**
- **X1-G candidate:**
  - `build_x1.py` (deterministic generator with reruns), `x1_predictions.py` (calibration-B pools, frozen v5 predictor), `x1_analysis.py` (frozen v5 rules; X1 loader identical to v5 on real data), `x1_stage.py`, `pin_x1.py` (candidate / check; Freeze 1 gated, **not executed**);
  - protocol-consistency tests;
  - the implementation choices awaiting owner confirmation are in `docs/X1_FREEZE_CANDIDATE.md` §2.
- **Reports.** `docs/X1_FREEZE_CANDIDATE.md` and `docs/X1_AWS_DEPLOYMENT_READINESS.md` (blockers B1–B7, the approval sequence, costs ≈ $40 planned / $52 pessimistic).

## ADR-X1-B1-TRACES — B1 applied; per-phase trace-freeze ordering; identity and alignment checks (2026-11-24)
- **B1 (owner-approved, policy only).**
  - The live `quotashift-x1-operator` inline policy matched its creation version (`6700309`), so there were no unexpected differences.
  - The diff to the reviewed `9727889` was two read-only Allow statements.
  - Applied 21:15:11. Afterwards: live == reviewed; trust, session, tags and description unchanged; simulator 23 of 23 guard rails and 54 of 54 required actions.
- **Trace ordering.** Per-phase schedule and trace files (calA, calB, main) with gated per-phase pins:
  - calA before any calA run;
  - calB after calA completed and rates selected, before calB;
  - main after calB completed, with predictions and rates (Freeze 3), before main.
  
  The stage driver re-checks pins, file checksums and start times before every live block.
- **H5.** Parameters are named constants, tested against the frozen v5 values (entropy 81000, MC 200, LOSO 50, τ floor 5 ms, ρ obs ≥ 5 ms with ≥ 3 runs, fallback = v5 `rho_rel` with provenance).
- **Alignment and identity.**
  - Clock offset from the server `Date` header (Phase 1; pass ≤ 2 s, fail > 5 s); arm windows shifted by it.
  - `platform_identity`: model, server-reported revision, vLLM 0.17.1, `x1_<plat>_` prefix, protocol 5 and all 14 v5 gates.
  - `server_identity` per platform.
- **Infrastructure.**
  - Owner and budget email moved to the git-ignored `owner.auto.tfvars`.
  - `deploy` refuses plans without the budget alarm.
  - `stop-gpu` stops runner tasks first.
  - `run-stage` checks the runner, vLLM and the G1-only stage token.
  - State-bootstrap plan prepared (7 to add); not applied.
- **Freeze 1.** Manifest prepared (`docs/X1_FREEZE1_REQUEST.md` §7). NOT executed.

## ADR-X1-G0M0-P1-RECOVERY — g0m0 Phase 1 measurement defect and the single approved re-run (2026-11-25)
Written **before** the re-run, from the read-only forensic review of attempt 1 (`6b6ca7b`). Owner approval: "approve recovery".
- **Attempt 1 (kept as recorded):** `experiments/x1/g0m0/HOST_VERIFICATION.attempt1.json` (sha256 `ef6c6b47…`); raw files
  under `reports/x1/g0m0/preflight/attempt1/` and the server log under `.../evidence_2026-11-25/` (both git-ignored, with checksums).
- **Defect 1, `sampler_overhead` "no sampler summary".** The driver ran the frozen sampler in daemon mode for about 40 s.
  Daemon mode reports its own CPU only every 60 samples; the SIGINT sent by `sampler_stop` is ignored by a background job
  started from a non-interactive shell, and the follow-up SIGTERM ends it without a summary. So no overhead value existed.
  Indirect bound from the idle telemetry: all non-vLLM CPU ≈ 0.005 core (limit 0.01). Not a substitute for the check.
- **Defect 2, `sampler_equivalence` (on 47.16 ms vs off 56.50 ms, frozen nearest-rank medians, Δ −9.34 ms).** The ON pass
  re-sent the 20 prompts the OFF pass had just sent, with prefix caching on and no reset. The server log shows a prefix-cache
  hit rate of 0.0% through the OFF pass and 21.8% → 40.2% exactly during the ON pass. The descriptive `ttft_floor_ms`
  (48.30 / 56.53, Δ −8.24) used `statistics.median` instead of the frozen nearest-rank rule, hence two different numbers.
- **Fix (driver `scripts/x1_preflight.py` only; nothing frozen changes: sampler, checks, thresholds, 20 + 20 prompts):**
  1. verified `/reset_prefix_cache` immediately before each TTFT pass (new fail-safe check `ttft_passes_cache_cold`);
  2. Phase 1 sampler run with a finite `--duration 65`, waited on until it exits and writes its `summary` line, which
     `overhead()` reads (Phase 2 is unchanged: its 120 s block already yields periodic overhead lines);
  3. per-request TTFTs saved; descriptive medians use the frozen `pf.pctl` rule.
- **Single re-run, outcome fixed in advance.** The whole g0m0 Phase 1 is re-run once, every check included. Pass → the
  batch continues as approved (Mistral). Any failure → stop; no further attempt. No optional OFF/ON/OFF repetition.

## ADR-X1-A1-PROPOSAL — Amendment A1 (sampler on/off equivalence) drafted, NOT in effect (2026-11-25)
- **Trigger.** Owner decision Option A after g0m0 Phase 1 attempt 2 failed `sampler_equivalence` (+1.23 ms, `9427ddf`).
- **Finding.** The frozen rev 4 point rule (two nearest-rank medians of 20) has no defined error rate on this host. Simulated on attempt 2's noise:
  - P(fail | no effect) ≈ 0.53;
  - P(pass | 0.9 ms shift) ≈ 0.45;
  - P(pass | 1.5 ms shift) ≈ 0.36.
- **Proposal.** `docs/X1_AMENDMENT_A1_SAMPLER_EQUIVALENCE.md`:
  - paired-segment TOST, α = 0.05;
  - K = 24 balanced OFF/ON pairs × 80 identical-prompt requests, each segment cache-cold with 3 warm-ups;
  - δ = max(1 ms, 2% × OFF p50), unchanged from rev 4;
  - sized by `scripts/x1_amendment_a1_power.py` against criteria fixed in code before it first ran.
- **Comparator.** Strict 95% would need K = 40 × 60.
- **Status.** Explicitly post hoc. Both FAIL attempts stand and are never reclassified.
- **Nothing frozen modified.** On approval, A1 is pinned in a separate manifest (`AMENDMENT_A1_SHA256.json`, token `x1_amend_a1`). One amended g0m0 run needs `x1_preflight_a1_g0m0`; a fail stops the platform with no retry.

## ADR-X1-A1-RESULT — the single amended g0m0 Phase 1 run: FAIL under Amendment A1; stopped (2026-11-25)
- **Run.** 07:32:00–07:54:40 EST on the same Qwen server (process start 1795583406.76, no restart), under A1 pinned at `a5543f2` (manifest `d99bdbae…`), approval `x1_preflight_a1_g0m0`.
- **Measurements.** 48 segments × 80 measured requests (3,840 measured + 144 warm-ups), 0 errors; every reset and every sampler state verified.
- **A1 sampler_equivalence: FAIL.**
  - Mean pair difference ON − OFF = +0.853 ms (sd 1.691, SE 0.345, df 23).
  - 90% CI **[+0.262, +1.445] ms** vs δ = 1.048 ms (2% of the 52.40 ms OFF median). The 95% CI [+0.139, +1.567] is reported only.
- **Every other Phase 1 gate passes,** including `sampler_overhead` (0.055% of a core) and the smoke block (all 14 gates).
- **Legacy rev 4 rule** (pooled, reported only, non-gating): would have passed (+0.58 ms).
- **Consequence.** Per A1.6 the result is final. g0m0 is not admissible; no further attempt. Recorded as produced in `HOST_VERIFICATION.json`; attempts 1 and 2 unchanged.

## ADR-X1-CLOSEOUT — X1 closed at G0 preflight; X2 proposed separately (2026-11-25)
- **Owner decision.** Accept the final A1 FAIL (`fb81bef`). X1 G0 confirmatory execution stops; no retry, waiver or further amendment.
- **Closeout** (`docs/X1_CLOSEOUT.md`; descriptive figures from `scripts/x1_closeout_descriptive.py` → `reports/x1/X1_CLOSEOUT_DESCRIPTIVE.json`):
  - g0m0 is not admissible, because equivalence was **not established**.
  - It is **not** evidence of an effect above δ (one-sided p = 0.71).
  - A positive ON-procedure shift is detected: +0.85 ms, 90% CI [+0.26, +1.44], concentrated in 5 of 24 pairs.
  - X1 produced no confirmatory data.
- **Why the 2 × 2 cannot continue unchanged:**
  - the anchor is permanently inadmissible;
  - every remaining platform's calibration grid is anchor-relative (s_p, `X1_FREEZE_CANDIDATE.md` §2 / frozen `build_x1.grid`);
  - the factorial loses its reference cell;
  - the instrument is unqualified on the G0 host.
- **The remaining three platforms** could reach GENERALISES only with 3 of 3. They cannot be run as frozen; none was tested.
- **X2** (`docs/PROTOCOL_X2_DRAFT.md`): a separate draft. It has no in-band GPU-host instrumentation, boundary-snapshot accounting, a pre-registered instrumentation-invariance gate sized for heavy tails, platform-local self-calibration with no anchor, a focused hypothesis set (H1 effect, H2/H3 cap-dependence, H4 localisation), new seeds (20990–23023) and new `x2_*` approvals.
- **Unchanged.** No X1 or v5 frozen file changed; nothing was run.

## ADR-X2-OFFLINE — X2 offline preparation: instrumentation, Q1 sizing, implementation, freeze candidate (2026-11-25)
- **Owner review of rev 1 (`dbca42a`):**
  - full 2 × 2, with gpu-node-2 kept;
  - offline Q1 sizing approved;
  - before/after snapshots accepted on condition (no intra-arm bursts);
  - C = 32 and direct kept;
  - 1.25× and the new seeds kept.
  
  Protocol rev 2 is `docs/PROTOCOL_X2_DRAFT.md`, a freeze candidate.
- **Host audit** (`docs/X2_HOST_AUDIT.md`; read-only):
  - **G0:**
    - the runner ↔ gpu-node-2 path is **Wi-Fi at both ends** (RTT sd 22.5 ms);
    - a k3s agent (server unreachable, no pods), a desktop session and package / sysstat timers are resident;
    - no telemetry exporters.
  - **G1 under X1 targets:** DCGM was scraped on the GPU host during arms, and the X1 sampler daemon ran.
  - **Harness:** the frozen v5 harness scrapes `/metrics` every 0.5 s inside arms (kept; included in qualification).
- **Instrumentation** (`docs/X2_INSTRUMENTATION_SPEC.md`):
  - no harness host action and no GPU polling inside measured windows;
  - boundary snapshots: before → 15 s guard → arm → after;
  - G0 transport ssh; G1 an idle HTTP snapshot daemon (Terraform, off by default; X2 overlay disables the sampler and DCGM);
  - opt-in `QUOTASHIFT_X2_BOUNDARY` hook in `src/quotashift/local.py` (not v5-pinned; inert when unset, tested);
  - `gpu_telemetry: none` target option (default unchanged).
- **Q1 sizing** (`scripts/x2_q1_power.py`, three runs, all kept):
  - **run 1:** boundary error;
  - **run 2:** no valid candidate. T1 is liberal under X1-shaped intermittent effects (0.071); bootstrap-t 0.083; trimmed mean 0.44;
  - **run 3:** size checked at each design's own K, and a strict 95% interval added (declared before the run).
  - **Chosen:** **T1s, K = 64, M = 40** — worst size 0.039, power 1.00 base / 0.806 pessimistic, about 58 min on G0.
  - **Power collapses** to 0.01–0.20 when 20–30% of segments are up to 10 ms slow in both arms.
- **Implementation (not frozen):**
  - `scripts/build_x2.py` (self-calibrated grid, no anchor);
  - `x2_stage.py`, `x2_qualify.py`, `x2_select_rates.py`, `x2_analysis.py` (frozen v5 rules), `freeze_x2_traces.py`, `pin_x2.py`;
  - `x2_host_snapshot.py`; `src/quotashift/x2/{snapshot,qualification}.py`;
  - X2 targets and `envs/research.x2.tfvars`;
  - tests for each.
  
  `pin_x2.py` re-verifies the v5 pins and the X1 manifests at every check.
- **Not done:** X2 Freeze Commit 1, any live qualification, calibration or main run, any AWS action, any server restart.

## ADR-X2-F1 — X2 Freeze Commit 1 and G1 orchestration (2026-11-25)
- **Freeze 1** (`x2_freeze1`, the owner's autonomous plan): pinned the reviewed `6fc5707` candidate unchanged (24 files). Manifest sha256 `b5033468…`; every freeze check matches.
- **G1 orchestration** (`aws_ops.sh x2-inputs` plus the X2 `run-stage` branch, `scripts/x2_runner_entry.py`):
  - SHA-256-pinned per-phase inputs;
  - only the frozen X2 drivers run;
  - qualification uses ECS Exec, because the frozen driver needs an interactive "yes".
- **Defects fixed, all outside the frozen set:**
  - runner `entryPoint` (overrides were prefixed by the image ENTRYPOINT);
  - the image now carries every pinned file, selectively, and no raw evidence;
  - `git` in the image;
  - runner-writable directories;
  - bash 3.2 empty-array expansion.
- **Proposed, not applied:** operator IAM `ecs:ExecuteCommand`, runner container only.
- **Readiness baseline:** Wi-Fi at both ends (ICMP sd 33.2 ms); `network_ready: false`.

## ADR-X2-A2 — X2 Amendment A2: stratified competitor arrivals (DRAFT; owner decision, not frozen) (2026-11-26)
- **Trigger:** the frozen arrival-coverage gate refused the g1m0 main freeze. At the selected low rate of 10 tok/s, the decode competitor sends N = 4 requests per arm.
- **Owner's choice:** coverage-preserving stratified arrivals, i.e. one Uniform draw per stratum of width T/N from a new predeclared stream (103). It applies to the attack, the token-matched control and the A/A replicate; victims are unchanged.
- **Rejected:**
  - a seed-skip rule;
  - closing the platform as infeasible;
  - any change to rates, seeds, n, caps, gates or thresholds.
- **Implemented additively,** so no frozen file changes:
  - a `ScenarioConfig` subclass selected only by `protocol_amendment: X2-A2` / `competitor_arrival_law`;
  - a separate scenario root `experiments/x2_a2/`;
  - A2 wrappers around the frozen freeze and stage drivers;
  - separate tokens (`x2_amend_a2`, `x2a2_freeze_main_<p>`, `x2a2_main_<p>`).
- **Documents:** `docs/PROTOCOL_X2_AMENDMENT_A2.md`, `docs/X2_AMENDMENT_A2_REVIEW.md`.

## ADR-X2-A3 — X2 Amendment A3: sequential token counting for Mistral (DRAFT; owner decision, not frozen) (2026-11-27)
- **Trigger:** the frozen exact-tokenization gate refused the g1m1 calibration-A freeze. Two diagnostic boots showed:
  - concurrent vLLM 0.17.1 `/tokenize` in mistral mode sometimes appends a trailing `</s>` (id 2);
  - sequential `/tokenize` equals the pinned offline tokenizer;
  - `/v1/completions` prompt usage is exact at every concurrency tested.

  The server-side mechanism is a hypothesis, not established.
- **Owner's choice:** count Mistral prompt tokens with exactly one `/tokenize` in flight, at every count site: the
  calA and main freezes, and the runtime pre-send recalibration plus exact `verify_trace` in every block.
- **Rejected:**
  - counting via `/v1/completions` (it would warm the prefix cache);
  - a different `--tokenizer-mode` (a serving change that would require requalification);
  - silently dropping a trailing EOS (a correction, not a measurement);
  - editing the frozen `VllmTokenizer` (a v5 pin).
- **Implemented additively,** so no pinned byte changes:
  - `quotashift.workload.tokenize_a3`;
  - an env-gated hook in the previously empty, unpinned `quotashift/workload/__init__.py`;
  - `scripts/x2_a3.py`, which runs the frozen drivers unchanged;
  - write-once pins (`x2_amend_a3`).

  It uses the same call-time rebinding pattern as A2's `a2_loader`. Non-Mistral models get the frozen class.
  Two fail-closed guards were added (`count == len(tokens)`, no trailing EOS); A3 never corrects a count.
- **Documents:** `docs/PROTOCOL_X2_AMENDMENT_A3.md`, `docs/X2_AMENDMENT_A3_REVIEW.md`.
- **Frozen (2026-11-27 13:58:45Z), owner approval "approve A3 freeze and runner dispatch change".**
  - `experiments/x2_a3/AMENDMENT_A3_SHA256.json` pins 6 files and records the v5, X2, A2, X1 and A1 manifest hashes.
  - The pinned code equals the code validated in run 2.
  - Runner dispatch: g1m1 freeze and stage kinds go through `scripts/x2_a3.py`; plain X2 main is refused for g1m1;
    g1m0 and qualification commands are unchanged.
  - The runner image has not been rebuilt.

## ADR-X2-G0-PREP — G0 offline readiness; counter-identity guard (2026-11-27)
- **Context:** G1 is complete (g1m0, g1m1). G0 (gpu-node-2) is expected around 11-29 and still needs wired Ethernet.
- **Decision:** add a non-frozen, read-only operator guard, `scripts/x2_counter_check.py`, run before every G0 phase pin.
  - Mistral traces must carry the X2-A3 sequential identity; every other model must carry the frozen identity.
  - Reason: G0 runs from a terminal, without the G1 runner's forced dispatch.
- **Not changed:** the frozen drivers, A2, A3, every protocol file and every threshold.
- **Recommended for owner decision:** use A2 for G0 main, as on G1.
- **Documents:** `docs/X2_G0_READINESS.md`, `docs/X2_G0_RUNBOOK.md`, `docs/X2_AWS_EVIDENCE_AND_CLEANUP.md`.

## ADR-X2-A4 — X2 Amendment A4: G0 wired transport (DRAFT; owner decision, not frozen) (2026-11-29)
- **Context:**
  - The X2 Freeze 1 G0 target files pin `backend_url` to the gpu-node-2 Wi-Fi address. They were frozen before the
    wired network existed.
  - B-X2-1, which predates every G0 measurement, requires the G0 measured path to be wired.
  - The wired network 10.10.10.0/24 has no gateway, so the frozen URL can never use it.
- **Owner decisions (2026-11-29):**
  - both G0 models run on gpu-node-2, sequentially;
  - addresses: runner 10.10.10.10, gpu-node-2 serving and SSH 10.10.10.2;
  - gpu-node-1 stays outside X2;
  - X2-A2 for both G0 main stages; X2-A3 only for Mistral counting;
  - every frozen artifact is preserved.
- **Decision:** a load-time overlay, `quotashift.x2.transport_a4`, called from the previously unpinned
  `quotashift.targets.load_target`.
  - It replaces exactly `backend_url` with `http://10.10.10.2:8000` for `x2-g0-qwen` and `x2-g0-mistral` only.
  - It applies only to target files whose bytes equal their X2 Freeze 1 pins.
  - Activation: `QUOTASHIFT_X2_TRANSPORT=X2-A4`.
- **Fail-closed rules:**
  - a G0 target with the variable unset, an unknown value, a missing or changed A4 freeze, or a non-wired
    `QUOTASHIFT_X2_SSH_HOST` is refused;
  - the frozen drivers load the target after their approval and TTY checks and before any request, so a forgotten
    override costs no traffic and no qualification attempt.
- **Rejected:**
  - editing the pinned target files (would break X2 Freeze 1);
  - a new target file such as `x2-g0w-qwen.yaml` (the frozen Wi-Fi targets would stay loadable, so forgetting the
    switch would silently run over Wi-Fi, and the pinned runbook and records name the frozen targets);
  - a `QUOTASHIFT_BACKEND_URL`-style free-form override (it does not fail closed and accepts any address);
  - changing `/etc/hosts` or DNS (invisible to provenance).
- **Not changed:** every v5, X2, A2, A3, X1 and A1 byte; models, revisions, flags, prompts, tokens, counters, seeds,
  arrival laws, gates, thresholds and hypotheses.
- **Documents:** `docs/PROTOCOL_X2_AMENDMENT_A4.md`, `docs/X2_AMENDMENT_A4_REVIEW.md`.
- **Freeze:** pending the owner token `x2_amend_a4`.

## ADR-X2-A5 — X2 Amendment A5: owner pre-authorization of G0 stages (operational) (2026-11-29)
- **Context:**
  - Every frozen live X2 driver needs an owner token and a TTY "yes" per stage.
  - G0 is a chain of stages lasting hours (about 14.7 h for g0m0 calA through g0m1 main). Each "yes" idles the GPU
    until the owner returns; on 2026-11-29 the rig waited 16:09–17:37 for the calA "yes".
  - The owner asked for an explicit, auditable, pre-authorized workflow that keeps every scientific parameter and
    frozen artifact.
- **Decision:** `scripts/x2_a5.py`, which is not a change to any frozen file.
  - A one-time authorization manifest names the scope, the exact steps (argv and token), the frozen hashes, the base
    commit, the server identity, the transport, expiry, revocation, the no-retry rule and the audit locations.
  - The manifest is committed, approved by the owner, and sealed with `x2_a5_authorize_<id>`.
  - `exec` re-verifies the authorization for each live step, then calls the same frozen functions the frozen `main()`
    calls with `interactive_ok=True`. Equivalence is tested against each frozen `main()`.
  - `run` walks the steps in the frozen runbook order. A gate runs before each step and evidence is checked after it;
    it stops at the first problem.
- **Rejected:**
  - Piping "yes" into stdin, or a fake TTY in production: a hidden bypass.
  - Setting `QUOTASHIFT_IN_VPC_RUNNER=1` on the Mac: it would mislabel the run as the G1 in-VPC path.
  - Editing the frozen drivers: it would break the X2, A2 and A3 pins.
- **Not changed:**
  - Any measured quantity, sample count, load shape, rate rule, threshold, seed, stopping rule or analysis.
  - The frozen single-rerun allowance, which stays manual and owner-only; A5 never reruns.
  - Interactive runs without A5.
- **Scientific note:**
  - The only outcome A5 reads is the frozen rate rule's `low` and `low_feasible`, plus the owner's pre-data low = 5
    stop.
  - The inter-stage idle time becomes shorter. This is a recorded limitation, not a parameter.
  - A5 is prospective. g0m0 qualification and all G1 stages keep their interactive provenance.

## ADR-X2-A6 — X2 Amendment A6: A5 changeover-check correction and g0m1-only scope (operational) (2026-11-30)
- **Context:**
  - Campaign `a5-20261129-dfb9a977` completed g0m0 (calA 6/6, main 4/4, evidence and A4 audit OK; `811e25e`).
  - It then stopped at `g0m1.changeover` (`8ceb5b1`, 2026-11-30 00:57 EST) before any g0m1 traffic. The Mistral
    server had started correctly from the frozen template, but A5 compared its flags against the template's shared
    flags only. The g0m1 `EXTRA` flags (`--tokenizer-mode/--config-format/--load-format mistral`) made a correct
    server fail. My A5 tests never ran this check with the real g0m1 flags.
  - Owner decision (2026-11-30): "go with option 1, fix A5 and authorize g0m1".
- **Decision:** `scripts/x2_a6.py` is a copy of the frozen A5 driver with three changes, and A5 stays byte-identical:
  - the changeover compares against the shared flags plus the platform's `EXTRA` from `x1_g0_server.sh`;
  - scope `g0m1` alone is allowed once g0m0 is complete, with the completed g0m0 records as frozen inputs;
  - A6 identity (paths, tokens, lock, revocation), with A5 kept in the pin chain and in the concurrency checks.
- **Rejected:**
  - Editing `x2_a5.py`, which would break the A5 pin and rewrite a frozen artifact.
  - Editing the preflight script, which other records depend on, and whose output is a record not a gate.
  - Running g0m1 manually per stage, which the owner did not choose.
  - Monkey-patching A5 at import, which is harder to audit than a diffable copy.
- **Not changed:** any measured quantity, sample count, load shape, rate rule, threshold, seed, stopping rule or
  analysis; the g0m1 steps are byte-identical to the g0m1 slice of the owner-approved A5 authorizations.

## ADR-X2-FINAL — X2 final analysis: frozen analysis unchanged; descriptive add-ons separated (2026-11-30)
- **Context:** all four platforms are complete. The owner authorized the final audit, analysis and write-up, with no
  peeking before spec verification and no outcome-driven changes.
- **Decision:**
  1. Verify the specification and audit the evidence outcome-blind (`scripts/x2_final_audit.py`), then commit
     (`d816c19`).
  2. Run the frozen `x2_analysis.py` unchanged.
  3. Compute descriptives in a separate script (`scripts/x2_final_descriptive.py`) that uses only the frozen loaders
     and v5 helpers: per-cell intervals, TTFT decomposition, Welch contrasts and model × GPU ratios, with no p-values.
  4. Write a write-once SHA-256 provenance manifest (`scripts/x2_final_manifest.py`).
- **Rejected:**
  - patching `x2_analysis.py` to emit more descriptives, because it is frozen;
  - any test not in protocol §6, such as an interaction test, "ratio > 1" or the C8-vs-C32 contrast, because none was
    pre-registered.
- **Outcome:** NOT REPLICATED AT THIS POWER (H1 0/4; H2, H3 and H4 4/4).

## ADR-X2-CLOSEOUT — Research closeout: backup, AWS plan, v5 comparison, paper review (2026-11-30)
- **Backup.** The owner's newly attached external USB SSD was the only independent destination, so it was used.
  - `scripts/evidence_backup.py` copies every git-ignored evidence file, the home archives and a git bundle, then
    verifies by re-hashing.
  - Rejected: S3, which is in the account a teardown would remove and is not independent of AWS; GitHub, which is
    public; gpu-node-2, which is not the owner's chosen medium and is a shared desktop.
- **AWS.** Inventory and plans used only the least-privilege roles, never root, with `-lock=false` and no Cost
  Explorer.
  - Recommended: the targeted removal of the NAT, EIP and route.
  - Rejected: the `network_mode` switch, which touches 18 resources and breaks the private-network check.
  - Not executed.
- **v5 comparison.** X2's own slot-demand definition was applied unchanged to the frozen v5 runs.
  - Finding: the same load and slot demand, but a different arrival law.
  - The draft's "moderate load" explanation was withdrawn.
  - Paper wording was aligned with the A2 review: different estimand, no causal claim.
- **Review before revision.** Discrepancies were committed in `FINAL_PAPER_STATISTICAL_REVIEW.md` (`33496aa`) before
  any draft was changed.
  - The original provenance manifest is kept as history; a closeout manifest supersedes it for current files.

## ADR-X2-CLOSEOUT-2 — Owner decisions D1–D6 and their execution (2026-11-30)

| Decision | Ruling | Outcome |
|---|---|---|
| D1 | **Approved**: remove the X2 NAT gateway, EIP and route | executed via the reviewed targeted plan (C01–C03, `docs/X2_AWS_CLOSEOUT_COST_AUDIT.md` §4): 3 deletes, nothing else; saves $1.20/day |
| D2 | Backup encryption: **owner only** | not touched; the drive was not modified (C04) |
| D3 | Root keys and local credentials: **not authorized** | not used, not modified |
| D4 | Cost-allocation tags and Cost Explorer: **not authorized** | none; costs remain configuration-based estimates |
| D5 | Revised paper wording: **accepted** | preserved as committed (`fbfe7c7`) |
| D6 | Follow-up: **deferred**, documentation only | recorded in `FINAL_CLOSEOUT.md` §8; not pre-registered |

## ADR-X2-PAPER — Manuscript from the frozen record (2026-11-30)

**Context.** The owner asked for a complete research paper in `paper/` (IEEE LaTeX). No new experiment, inference
call or AWS/GPU activity was allowed, and frozen artifacts could not change.

**Decisions:**
- **Data and the confirmatory verdict.** Every data-bearing figure and table is regenerated by
  `paper/scripts/make_assets.py` from frozen outputs only.
  - It asserts that the descriptive cell ratios equal `ANALYSIS_X2.json`.
  - It records the SHA-256 of its inputs in `paper/figures/SOURCES.json`.
  - Its PDFs are byte-reproducible.
  - The verdict, NOT REPLICATED AT THIS POWER, is reported as frozen.
- **Holm-adjusted p-values (Table IV).** Shown as the step-down transform of the frozen unadjusted p-values. They
  are a presentation of the frozen decisions, not a new test.
- **Descriptive vs confirmatory.** The "ratio > 1" observation, the delay decomposition, the Welch contrasts, the
  model × GPU contrasts and the v5 operating-point comparison are labelled descriptive. The arrival-law explanation
  is labelled untested, following the A2 review and review D1/D2.
- **One-seed timeline (Fig. 2).** It uses the first preregistered seed (23000), chosen before looking, not a
  selected example, and it is labelled illustrative.
- **References.** They were verified against usenix.org, Crossref or OpenAlex; DBLP refused automated access. There
  are no placeholder citations.
- **Left to the owner (red TODOs in the PDF):**
  - authors;
  - acknowledgments and the AI-assistance disclosure;
  - the archive DOI.
- **The claim-to-evidence matrix** is `paper/CLAIM_EVIDENCE_MATRIX.md`.

## ADR-X2-PAPER-R1: major revision of the X2 manuscript (2026-12-01)

- **Scope.** This was a presentation and accuracy revision only.
  - No new experiment, inference, GPU or AWS action.
  - No change to frozen data, analysis code, hypotheses, decisions or the verdict.
- **Single rounding from full precision.** The paper generator now reads `DESCRIPTIVE_X2.json` and
  `V5_X2_OPERATING_POINT.json` instead of their 4-decimal CSV views. It asserts exact equality with
  `ANALYSIS_X2.json`.
  - This fixed the 1.117 vs 1.118 and 0.998 vs 0.997 table disagreements, and the 57.6 vs 57.7 ms disagreement.
  - Bounds that would print as 1.000 now get 4 decimals.
- **Nominal vs realized load.** Tables III and VIII now state which they show.
  - Table III shows the calibration set point L. Table VIII shows the realized authorized rate after integer request
    counts.
  - This resolves 215/216 and 10/11 from the source (`build_v5.count`, `_token_matched_fixed_control`).
- **Contributions reframed** as C1 (gateway-local interference, descriptive plus H2–H4), C2 (the negative
  preregistered replication) and C3 (average occupancy did not predict interference; a measured discrepancy;
  arrival timing untested), plus M (method).
- **Statistical language.**
  - "Equivalent to zero" and "vanished" are replaced by "within the equivalence margin".
  - The paper now discloses that the [0.8, 1.25] margin also classifies X2a as equivalent.
- **Anonymity.** The author block is anonymized for double-blind review, and the red TODO placeholders are removed.
  A short AI-assistance statement is included.
- **References.** 10 references were added and verified on 2026-12-01, for 39 in total.
- **Record.** `paper/REVISION_REPORT.md` and `paper/REVIEWER_SELF_ASSESSMENT.md`.
- **Frozen-file artifact, documented and not edited.** `reports/x2/final/V5_X2_OPERATING_POINT.md` prints g1m1's
  attack victim queue as 42.2 ms; full precision gives 42.1.

## ADR-X2-PAPER-R2: submission-readiness revision of the X2 manuscript (2026-12-01)

- **Scope.** Writing only.
  - No experiment, GPU, AWS or inference call.
  - No change to frozen data, analysis code, hypotheses, thresholds, decisions or the verdict.
  - No new statistical test and no new reference.
- **Replication framing.** The title says "Evaluation", not "Replication". Abstract, §I, §III, §VI-B, §VII-A, §VIII
  and §IX now state:
  - A2 changed only the competitor arrival law; counts, budgets, shapes, caps, seeds and victims stayed fixed.
  - X2 is not an exact replication of v5.
  - v5's qualitative pattern reappeared, but its magnitude did not.
  - The gap cannot be attributed to a single factor.
- **"Partial replication" rejected as a label.** It could be read as softening the frozen negative verdict, and the
  "qualitative" part is partly descriptive. The frozen verdict labels are kept verbatim.
- **Novelty.** Contributions are now C1–C4 (C4 = methodology). A hand-written positioning table (Table I) and a hedged
  gap paragraph were added. No invention claims.
- **Two versions.** `main.tex` is the full-length version (14 pp.). `submission.tex` + `sections_submission/` is the
  submission version: its main text ends on p. 10, before the references. Both share the abstract, generated tables,
  figures and bibliography. The cuts are listed with where each item is retained. Fonts, margins and figure sizes are
  unchanged. No venue compliance is claimed.
- **Records:**
  - `paper/SUBMISSION_READINESS_REPORT.md`;
  - `paper/REPLICATION_FRAMING_AUDIT.md`;
  - `paper/NOVELTY_GAP_ANALYSIS.md`;
  - `paper/THREE_REVIEWER_ASSESSMENT.md`;
  - `paper/CLAIM_EVIDENCE_MATRIX.md` (updated);
  - `paper/scripts/verify_provenance.py` (a read-only manifest verifier).

