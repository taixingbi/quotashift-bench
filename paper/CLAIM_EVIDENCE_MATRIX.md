# Claim-to-evidence matrix: QuotaShift X2 manuscript

Every headline claim in `paper/main.tex` and `paper/sections/*.tex`, traced to the frozen evidence that supports it.

**Statuses:**
- **Confirmatory:** a preregistered test from the frozen analysis.
- **Descriptive:** computed from frozen records after the analysis; no test, no multiplicity control.
- **Design / Record:** a fact about the protocol or the run record, not an outcome.
- **Untested:** an interpretation offered as a hypothesis.

**Source abbreviations:**
- `AN` = `reports/x2/ANALYSIS_X2.json`: the frozen analysis, `scripts/x2_analysis.py`, run unchanged.
- `CELLS` = `reports/x2/final/tables/cells_primary.csv`.
- `DEC` = `reports/x2/final/tables/x2a_decomposition_ms.csv`.
- `CON` = `reports/x2/final/tables/contrasts_descriptive.csv`.
- `OP` = `reports/x2/final/tables/v5_x2_operating_point.csv` and `reports/x2/final/V5_X2_OPERATING_POINT.{md,json}`.
- `AUD` = `reports/x2/final/FINAL_EVIDENCE_AUDIT.{md,json}`, committed at `d816c19`, before the analysis.
- `STAT` = `reports/x2/final/FINAL_STATISTICAL_ANALYSIS.md`.
- `REV` = `reports/x2/final/FINAL_PAPER_STATISTICAL_REVIEW.md`.
- `PROT` = `docs/PROTOCOL_X2_DRAFT.md`, frozen at X2 Freeze 1; amendments are `docs/PROTOCOL_X2_AMENDMENT_A{2..6}.md`.
- `V5` = `docs/RESULTS_V4_V5.md`, `reports/v5/analysis_A.json`: the earlier, unpublished protocol.

**Location notation:** section numbers follow the compiled PDF. In §VIII, the letter after the dash is the
paragraph letter, a)–i). Tables I–VIII and Figs. 1–5 are numbered as in the PDF.

**Checks:**
- **Numbers.** Every number in a generated table or figure is produced by `paper/scripts/make_assets.py`, which
  asserts that the descriptive cell ratios equal the frozen confirmatory ratios.
- **Inputs.** The SHA-256 hashes of its inputs are recorded in `paper/figures/SOURCES.json`.

## Headline claims

| ID | Claim (as stated) | Manuscript location | Experiment | Source | Numerical result | Status | Qualifications |
|---|---|---|---|---|---|---|---|
| C1 | Primary hypothesis H1 (X2a ratio > 1.25 at C = 8) is not supported on any platform | Abstract; §I Findings; §VI-B; Table IV; §IX | X2a, n = 24 per platform | AN `platforms.<p>.H1`, `families.F-H1` | p = 1 − 9.7e-9, 1 − 2.3e-9, 1 − 3.7e-8, 1 − 6.9e-8 (all > 0.9999); Holm-4 rejects none | Confirmatory | Per protocol, this is not evidence that the mechanism is absent (PROT §6) |
| C2 | Frozen verdict: NOT REPLICATED AT THIS POWER, 0 of 4 platforms replicate | Abstract; §I; §VI-B | X2a–X2d | AN `verdict`, `replicating_platforms`, `counts` | H1 0/4, H2 4/4, H3 4/4, H4 4/4 | Confirmatory | The verdict label is frozen wording. The result is not an underpowered null (C4) |
| C3 | X2a ratios 1.077 [1.038, 1.118], 1.075 [1.038, 1.112], 1.075 [1.033, 1.119], 1.079 [1.036, 1.124] | Abstract ("1.075–1.079"); §VI-B; Tables IV, V; Fig. 4 | X2a | AN `H1.primary`; CELLS | as stated | Confirmatory (estimates and CIs from the frozen output) | The 95% CIs are two-sided and descriptive; the H1 test is one-sided |
| C4 | The 95% CIs exclude 1.25 (upper bounds ≤ 1.124); the threshold is resolvable (above the A/A noise floor) | Abstract; §VI-B; §VIII-G | X2a, X2b | AN `H1.primary.ci95`, `H1.threshold_above_noise` = true for all 4 | Max upper bound 1.1240 (g1m1) | Confirmatory (noise rule); Descriptive (CI reading) | Specific to each platform's single low operating point |
| C5 | Every X2a 95% CI lies above 1.0, the only cell type to do so; the nearest other is the g0m1 X2b lower bound, 0.9996 | Abstract; §VI-B; §VII-A item 1 | X2a, X2b | CELLS `ci95_lo` | X2a lower bounds 1.0330–1.0384; g0m1 X2b 0.9996 | **Descriptive** | No "ratio > 1" test was preregistered, so this is not Holm-protected (stated in §VIII-G) |
| C6 | H2: D vs S on the direct vLLM path is equivalent within [0.8, 1.25] on all 4 | Abstract; §VI-C; Table IV | X2c, n = 10 | AN `H2`, `families.F-H23` | Ratios 0.999–1.006; p_TOST ≤ 8.5e-11; Holm-8 rejects all 8 | Confirmatory | The direct path changes admission and engine batching together (§VIII-F) |
| C7 | H3: D vs S at C = 32 is equivalent on all 4 | Abstract; §VI-C; Table IV | X2d, n = 10 | AN `H3` | Ratios 0.998–1.007; p_TOST ≤ 5.8e-11 | Confirmatory | Same seeds and arrival schedules as X2c |
| C8 | H4: backend TTFT is unchanged within [0.9, 1.1] and the engine queue is negligible | Abstract; §VI-C; Table IV | X2a | AN `H4`; CELLS `backend_*` | Backend ratios 1.006–1.014; p_TOST ≤ 3.8e-17; engine queue negligible in 48/48 arms per platform | Confirmatory | 3 of 4 backend CIs exclude 1.0 (small but nonzero; stated in §VI-C). The engine queue is engine-global, not per victim |
| C9 | 83–93% of the added delay is gateway-queue waiting; backend moves 0.4–1.6 ms; added TTFT +5.56/+5.45 ms (3090) and +15.49/+16.36 ms (L4) | Abstract; §VI-D; Table VI; Fig. 5 | X2a | DEC; CON (`added_*_ms`) | Shares 93/83/92/90%; queue +5.18/+4.52/+14.30/+14.75 ms | **Descriptive** | Arm means over seeds, not the geometric-mean estimand |
| C10 | C = 8 vs C = 32 and C = 8 vs direct ratio-of-ratios: 1.070–1.077 and 1.069–1.076; Welch CIs exclude 1 | §VI-D; Table VI | X2a/X2d, X2a/X2c | CON | e.g. g0m0 1.075 [1.034, 1.117] and 1.070 [1.031, 1.111] | **Descriptive** | Not preregistered; shares seeds, yet treated as independent (stated) |
| C11 | The relative effect is homogeneous: the X2a ratios span 0.0045; model and GPU contrasts lie within 0.998–1.004 | Abstract ("< 0.5%"); §VI-E; Table VII | X2a | CELLS | Contrasts 0.998, 1.004, 0.998, 1.003 | **Descriptive** | No interaction test was preregistered. GPU is confounded with host, path and runner |
| C12 | The absolute effect is about 3× larger on the L4, tracking baseline TTFT that is about 2.8× higher | §VI-E; §VII-A | X2a | DEC | Control user TTFT 66.6/68.5 vs 185.2/186.0 ms | **Descriptive** | Whole-platform contrast |
| C13 | On the L4, the competitor adds little slot demand (0.49 vs 0.47), but the cap already binds 3.6–3.7% of the time in control | §VI-E | X2a | OP | Time at cap, control/attack: 0.036/0.049, 0.037/0.051 | **Descriptive** | The design does not identify why the relative effects coincide (stated) |
| C14 | Victim SLO is at its ceiling: 1.000 (3090); 0.997–0.998 (L4); diff −0.0012 [−0.0030, 0.0007] | §VI-F | X2a, X2b | CELLS `slo_diff*`; DEC `victim_slo_success`; STAT §2.5 | as stated | Secondary outcome (frozen, descriptive) | The SLO is uninformative at this load |
| C15 | v5 H1 cell vs X2a g0m0: same load (200 vs 205 tok/s), ρ (0.433/0.576 vs 0.422/0.572) and mean in-flight (3.44/4.44 vs 3.34/4.40) | Abstract; §VII-B; Table VIII | v5 Stage A; X2a g0m0 | OP; V5 | as stated | **Descriptive** | Identical definitions applied to frozen per-run records |
| C16 | Arrival law differs: gap CV 0.99 vs 0.41; time at cap 10.7% vs 2.0%; victim gateway queue 57.7 vs 6.2 ms | Abstract ("about five times less often"); §VII-B; Table VIII; §IX | v5 Stage A; X2a g0m0 | OP | 0.1071 / 0.0198 = 5.4× | **Descriptive** | Date, server instance, baseline TTFT (85 vs 67 ms), victim count and n also differ |
| C17 | Whether the arrival law causes the smaller effect is **untested**; the A2 review had already stated, before any A2 data, that the estimands differ | Abstract; §I; §VII-B; §VIII-D; §IX | — | `docs/X2_AMENDMENT_A2_REVIEW.md` §4; REV D1, D2 | — | **Untested hypothesis** | Must stay labelled as untested (REV) |
| C18 | The "lighter load" explanation is not supported, and an earlier draft that offered it was withdrawn | §VII-B | — | REV D1; OP | — | Record | — |
| C19 | v5 effect 1.565 [1.236, 1.982] at C = 8; it vanishes at C = 32 (0.993) and on the direct path | Abstract; §I | v5 (earlier protocol) | V5 §3.2; `reports/v5/analysis_A.json` | as stated | Prior confirmatory result (v5 protocol) | Unpublished, internal to this project; one platform |

## Design, setup and integrity claims

| ID | Claim | Location | Source | Value | Status |
|---|---|---|---|---|---|
| D1 | 544 main runs, all paired; 14/14 gates in 16/16 cells; no reruns; no missing values; cache resets verified; engine counters 544/544; one server start per platform's main cells | §VI-A; §V-F | AUD §4, §3 | as stated | Record (outcome-blind audit) |
| D2 | Snapshots 544/544; 0 failed; 2 of 48 g0m1 X2a arms flagged | §VI-A; §VIII-E | AUD §4; AN `host` | as stated | Record |
| D3 | All four platforms passed Phase 1, Q0 and Q1 (T1s, K = 64, M = 40, 95% CI within ±max(1 ms, 2%)) | §V-B | `experiments/x2/<p>/QUALIFICATION.json`; PROT §4.3 | status `pass` ×4 | Record |
| D4 | Selected low loads 205, 215, 10, 10 tok/s; ρ_ctl 0.408, 0.418, 0.423, 0.426; the frozen rule is "closest to 0.43" | §V-C; Table III; Fig. 3 | `experiments/x2/<p>/RATES.json`; AUD §2 | as stated | Record |
| D5 | Main-stage control ρ 0.422–0.431 (3090) and 0.470–0.472 (L4), against calibration 0.408–0.426 | §VIII-D | OP; STAT §2.6 | as stated | Descriptive |
| D6 | Serving template: vLLM 0.17.1, fp16, max_model_len 4096, GPU memory utilization 0.80, prefix caching, max_num_seqs 256, max_num_batched_tokens 2048, plus the Mistral format flags | §V-A; Table III | `scripts/x1_g0_server.sh`; `infra/terraform/variables.tf` (`vllm_extra_args`, `vllm_model_args`); run manifests | as stated | Record |
| D7 | Model revisions `a09a3545` and `c170c708`, server-reported in every run | §V-A | AUD §1, §3; run manifests (`provenance`) | as stated | Record |
| D8 | Token matching, e.g. D 77 × 320 = 24,640 vs S 192 × 128 = 24,576 tokens (g0m0); 4 × 320 = 10 × 128 = 1,280 (L4) | §IV-B | scenario YAMLs `experiments/x2/<p>/main/*.yaml`; seed-23000 `requests.parquet` | as stated | Design |
| D9 | Victims: 3 × Poisson 0.3 req/s, log-normal prompts with median 64 tokens, 64 output tokens, TTFT SLO 2 s, E2E SLO 30 s, about 108 victim requests per arm | §IV-B | scenario YAML `benign`; `src/quotashift/scenario.py` (`short`); OP `victims` = 108.3 | as stated | Design |
| D10 | Stratified arrival law t_k = (k + U_k)T/N; the iid N = 4 coverage pass probability is 0.43 | §IV-B | `docs/PROTOCOL_X2_AMENDMENT_A2.md` §1–2 | as stated | Design (amendment) |
| D11 | Mistral `/tokenize` miscounts under concurrency (trailing EOS); the generation path equals the sequential count 212/212; A3 uses a sequential counter; 0 token mismatches in main cells | §V-D | `docs/PROTOCOL_X2_AMENDMENT_A3.md` §1–2; the `planned_vs_reported_tokens` gate in the cell manifests | as stated | Record |
| D12 | The G0 wired link (A4) overlays only `backend_url` | §V-A | `docs/PROTOCOL_X2_AMENDMENT_A4.md` §2; AUD §5 | — | Record |
| D13 | A5 stops: one before the first step (false-positive concurrency check), one at the g0m1 changeover (flag check ignored the Mistral flags); A6 corrects only that check; no traffic affected; g0m1 run fresh about 6 h later | §V-E; §VIII-H | `docs/PROTOCOL_X2_AMENDMENT_A5.md`, `_A6.md`; AUD §6; `docs/KNOWN_LIMITATIONS.md` | g0m0 main ended 05:56 UTC; g0m1 server start 11:45 UTC | Record |
| D14 | The G0 operator saw the G1 descriptive summaries before G0; all analysis quantities were pinned beforehand | §VIII-H | AUD §8; `reports/x2/final/ANALYSIS_SPEC_VERIFICATION.md` §4 | — | Record |
| D15 | Design power: P(REPLICATES) = 0.937 at 1.565 (τ = 0), 0.591 (τ = 0.2), 0.138 at 1.4 | §III; §VIII-G | `reports/x2/VERDICT_POWER.json`; PROT §6 | as stated | Design |
| D16 | Arm order alternates by seed | §V-F | cell `manifest.json` `arm_order` | attack-first on even seeds | Record |
| D17 | On G1 the instance was redeployed between stages; each stage ran on one server start | §V-A | AUD JSON (`qualified_server_start`, `calA.stage_server_start`, `main.stage_server_start`) | g1m0: 1795644609 / 1795652727 / 1795699350 | Record |
| D18 | Seed 23000 timeline: 0 victims queued > 1 ms in either arm; competitor holds 5.20 s (D) vs 1.34 s (S) | Fig. 2 caption ("about four times") | raw `results/x2_g0m0_X2a_*/*_fcfs_23000/requests.parquet` (private) | as stated | Descriptive (one seed, illustrative) |
| D19 | The order of work was: spec verification, then the outcome-blind audit, then the frozen analysis; the analysis reproduces byte-identically | §IV-F | `ANALYSIS_SPEC_VERIFICATION.md`; AUD; `PROVENANCE_SHA256_FINAL.json`; `FINAL_CLOSEOUT.md` §5, §9 (C04) | — | Record |

## Background claims (literature, not this study's measurements)

| ID | Claim | Location | Citation(s) |
|---|---|---|---|
| B1 | Prefill is parallel and decode is one token per pass, with a KV cache | §I, §II | `vaswani2017attention`, `pope2022scaling` |
| B2 | Iteration-level (continuous) batching; PagedAttention | §I, §II | `yu2022orca`, `kwon2023pagedattention` |
| B3 | Prefill/decode interference mitigations | §II | `agrawal2024sarathi`, `zhong2024distserve`, `patel2024splitwise` |
| B4 | TTFT and inter-token latency as serving metrics | §II | `zhong2024distserve`, `liu2024andes` |
| B5 | Queue-aware LLM scheduling and admission | §II, §VII-C | `wu2023fastserve`, `fu2024ltr`, `patke2024qlm`, `sun2024llumnix` |
| B6 | Token-weighted fairness (Virtual Token Counter) | §II, §VII-C | `sheng2024fairness` |
| B7 | Tail latency, interference and predictability | §II | `dean2013tail`, `li2014tales`, `leverich2014reconciling`, `lo2015heracles`, `gujarati2020clockwork` |
| B8 | Fragility of benchmark measurements | §I, §II, §VII-C | `mytkowicz2009wrong`, `kalibera2013rigorous`, `hoefler2015benchmarking` |
| B9 | Preregistration, TOST and Holm | §II, §III, §IV-E | `nosek2018preregistration`, `schuirmann1987tost`, `lakens2017equivalence`, `holm1979simple` |

## Known gaps (not claimed in the manuscript)

- No load dose-response in X2: a single operating point per platform.
- No i.i.d.-arrival main arm, so the arrival-law explanation (C17) is untested.
- No test of a model × GPU interaction; GPU is confounded with the platform.
- Per-victim engine queueing is not identifiable.
- Absolute GPU differences include the network path.
