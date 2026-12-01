# Claim-to-evidence matrix: QuotaShift X2 manuscript (submission-readiness revision, 2026-12-01)

Every headline claim in both manuscript versions, traced to the frozen evidence that supports it:
- **Full-length:** `paper/main.tex` + `sections/`.
- **Submission:** `paper/submission.tex` + `sections_submission/`.

The structure follows contributions **C1–C4**. C4 is the methodology, formerly "M". §6 adds the replication-framing
claims (F1–F5) and the positioning table (N1).

**Statuses:**
- **Confirmatory:** a preregistered test from the frozen analysis.
- **Descriptive:** computed from frozen records after the analysis; no test, no multiplicity control.
- **Design / Record:** a fact about the protocol or the run record, not an outcome.
- **Untested:** an interpretation offered as a hypothesis.

**Source abbreviations:**
- `AN` = `reports/x2/ANALYSIS_X2.json`: the frozen analysis, `scripts/x2_analysis.py`, run unchanged.
- `DESC` = `reports/x2/final/DESCRIPTIVE_X2.json`: full-precision descriptive output. Its cell ratios and CIs are
  asserted identical to `AN` by `paper/scripts/make_assets.py`.
- `OPJ` = `reports/x2/final/V5_X2_OPERATING_POINT.json`: full-precision operating points (the `.md` and `.csv`
  views round the same values).
- `AUD` = `reports/x2/final/FINAL_EVIDENCE_AUDIT.{md,json}`: the outcome-blind audit, committed before the analysis.
- `RATES` / `QUAL` = `experiments/x2/<p>/RATES.json` / `QUALIFICATION.json`.
- `PROT` = `docs/PROTOCOL_X2_DRAFT.md`, frozen at X2 Freeze 1; amendments `docs/PROTOCOL_X2_AMENDMENT_A{2..6}.md`.
- `V5` = `docs/RESULTS_V4_V5.md`, `reports/v5/analysis_A.json`: the earlier, unpublished protocol.
- `RAW23000` = `results/x2_g0m0_X2a_decode_vs_short_low_C8__{control,attack}/*_fcfs_23000/requests.parquet`
  (private, checksummed, in the verified backup).

**Location notation:** locations refer to the full-length PDF (`main.pdf`, 14 pages). §II, §III and §VIII use run-in
paragraph headings, cited by name.

The full-length and submission PDFs number their tables and figures differently:

| Content | Full-length (`main.pdf`) | Submission (`submission.pdf`) |
|---|---|---|
| Positioning (novelty) | Table I | Table I |
| Hypotheses | Table II | Table II |
| Cell design | Table III | Table III |
| Platforms | Table IV | Table IV |
| Confirmatory | Table V | Table V |
| 16 cells | Table VI | Table VI |
| Decomposition | Table VII | Table VII |
| Model × GPU | Table VIII | — (values stated in §VI-E text) |
| v5 vs X2 operating point | Table IX | Table VIII |
| Architecture | Fig. 1(a)+(b) | Fig. 1 (panel (a) only; panel (b) described in §IV-E text) |
| Timeline, seed 23000 | Fig. 2 | Fig. 2 |
| Calibration curves | Fig. 3 | — (values in Table IV and §V-B) |
| Forest plot | Fig. 4 | Fig. 3 |
| Decomposition | Fig. 5 | Fig. 4 |

**Section numbering.** The two versions have the same top-level sections (I–IX). In the submission version:
- §V has subsections A (Platforms), B (Qualification and calibration) and C (Amendments, campaign and sample sizes);
- full-length §V-B through §V-F map onto these.

**Rounding:** every printed 3-decimal ratio or bound is rounded once from full precision (`AN`, `DESC`, `OPJ`). A
bound that would print as 1.000 without being 1 is printed with four decimals (g0m1 X2b lower bound 0.9996; g0m0 H4
backend lower bound 0.9997).

## 1. Contribution-level claims

| ID | Claim (as stated) | Section | Experiment | Frozen source | Numerical evidence | Status | Limitations |
|---|---|---|---|---|---|---|---|
| **C1a** | Under a binding FCFS cap (C = 8), the token-matched decode-heavy competitor produced a small but consistent victim TTFT penalty on all four platforms | Abstract; §I Contributions C1; §VI-B (third qualification); §VII-A item 2; §IX | X2a, n = 24 per platform | AN `platforms.<p>.H1.primary`; DESC | R = 1.077, 1.075, 1.075, 1.079; lower 95% bounds 1.038, 1.038, 1.033, 1.036 | **Descriptive** ("R > 1" was not a preregistered test) | No multiplicity control; one operating point per platform; the frozen per-cell classification of X2a is "equivalent" |
| **C1b** | 83–93% of the added delay was gateway admission waiting; backend TTFT moved 0.4–1.6 ms; the added user TTFT was 5.56/5.45 ms (RTX 3090) and 15.49/16.36 ms (L4) | Abstract ("5–16 ms"); §I C1; §VI-D; Table VII; Fig. 5; §VII-C (Measured i) | X2a | DESC `cells.<p>/X2a.means_ms`, `contrasts.<p>.added_*` | Δqueue/Δuser = 5.177/5.564 = 93.1%, 4.523/5.446 = 83.1%, 14.298/15.488 = 92.3%, 14.750/16.361 = 90.2%; Δbackend = 0.39, 0.93, 1.19, 1.61 ms | **Descriptive** | Arm means over seeds, not the geometric-mean estimand |
| **C1c** | Backend TTFT equivalent within [0.9, 1.1] and engine queue negligible on all four platforms (H4) | Abstract; §I C1; §VI-C; Table V | X2a | AN `H4` | Backend R 1.006, 1.014, 1.008, 1.010; p_TOST ≤ 3.8e-17; `engine.all_negligible` = true ×4 | **Confirmatory** | Three of four backend CIs exclude 1.0 (stated). The engine histogram is engine-global, not per victim |
| **C1d** | Without the gateway, or with C = 32, the effect is within the equivalence margin [0.8, 1.25] (H2, H3) | Abstract; §I C1; §VI-C; Table V; §VII-A item 3; §IX | X2c, X2d, n = 10 | AN `H2`, `H3`, `families.F-H23` | Ratios 0.999–1.006 (H2), 0.998–1.007 (H3); p_TOST ≤ 8.5e-11 / 5.8e-11; Holm-8 rejects all 8 | **Confirmatory** | Equivalence within the margin, not exact absence. The margin is wider than the X2a effect (§VIII "Statistical power") |
| **C1e** | X2a/X2d and X2a/X2c ratios of cell ratios are 1.070–1.078 and 1.069–1.076; all Welch CIs exclude 1 | §VI-D; Table VII; §VII-C (Measured ii) | X2a vs X2d, X2c | DESC `contrasts` | e.g. g1m0 X2a/X2d 1.0775 [1.0330, 1.1239] | **Descriptive** | Not preregistered; the cells share seeds 23000–23009 but are treated as independent |
| **C2a** | H1 (R > 1.25 at C = 8) was not supported on any platform | Abstract; §I Results, C2; §VI-B; Table V; §VII-A item 1; §IX | X2a | AN `H1.p`, `H1.supported`, `families.F-H1` | p = 1 − 9.7e-9, 1 − 2.3e-9, 1 − 3.7e-8, 1 − 6.9e-8 (all > 0.9999); Holm-adjusted p = 1.000; none rejected | **Confirmatory** | Per protocol, this is not evidence that the mechanism is absent |
| **C2b** | Frozen verdict NOT REPLICATED AT THIS POWER; 0 of 4 platforms replicate | Abstract; §I; §VI-B; §VII-A; §IX | X2a–X2d | AN `verdict`, `replicating_platforms` | H1 0/4; H2, H3, H4 4/4 | **Confirmatory** | Frozen wording |
| **C2c** | Every X2a 95% CI excludes 1.25 (upper bounds ≤ 1.124); all lie within [1.033, 1.124] | Abstract; §I; §VI-B; §VII-A item 1; §IX | X2a | AN `H1.primary.ci95` | Upper 1.118, 1.112, 1.119, 1.124; lower 1.038, 1.038, 1.033, 1.036 | Confirmatory estimates; the CI reading is descriptive | At each platform's single operating point |
| **C2d** | The threshold was resolvable: X2b A/A R 0.995–1.007 and log 1.25 > 2 × the A/A half-width | §VI-B | X2b | AN `H1.threshold_above_noise` = true ×4; DESC `half_width95_log` | A/A R 1.002, 1.007, 0.995, 0.996 | Confirmatory (frozen noise rule) | — |
| **C2e** | Design power 0.937 at 1.565 (τ = 0), 0.591 (τ = 0.2), 0.138 at 1.4 | §III Design power; §VIII "Statistical power" | — | `reports/x2/VERDICT_POWER.json` | as stated | Design | Powered for the earlier magnitude, not for effects near 1.25 |
| **C3a** | v5 H1 cell vs X2a g0m0: realized load 200.0–200.5 vs 204.8–205.3 tok/s; ρ 0.433/0.576 vs 0.422/0.572; mean in flight 3.44/4.44 vs 3.34/4.40 (all within 3.5%) | Abstract; §I C3; §VII-B; Table IX; §IX | v5 Stage A; X2a g0m0 | OPJ `v5 A (L=200)`, `X2a g0m0` | Largest relative gap: control mean in flight 3.444/3.337 = 1.032 | **Descriptive** | Identical definitions applied to frozen per-run records |
| **C3b** | Time at cap 10.7% vs 2.0% (×5.4); victim gateway queue 57.7 vs 6.2 ms (×9.3) | Abstract; §I C3; §VII-B; §VII-C (Measured iv); Table IX; §IX | same | OPJ `gw_saturation_fraction`, `victim_gateway_queue_mean_ms` (attack arm) | 0.10707/0.01983 = 5.40; 57.651/6.193 = 9.31 | **Descriptive** | The date, server instance, baseline TTFT (85 vs 67 ms), victim count (112 vs 108) and n also differ |
| **C3c** | Arrival timing (iid, CV 0.99, vs stratified, CV 0.41) is a plausible but **untested** explanation | Abstract; §I C3; §VII-B; §VIII "Calibration…arrival law"; §IX | — | OPJ `competitor_gap_cv`; `docs/X2_AMENDMENT_A2_REVIEW.md` §4 | CV 0.989/0.992 vs 0.411/0.418 | **Untested hypothesis** | X2 has no iid-arrival main arm |
| **C3d** | In the earlier study, victim queueing tracked time at cap (Spearman 0.916 over 300 gateway arms) | §VII-B | v5 H5 | V5 §3 (H5 row) | as stated | Prior confirmatory consistency check (v5) | Earlier protocol, one platform |
| **C4** | Qualification (Q1 instrumentation invariance), A/A floor, outcome-blind audit, hash-pinned provenance; the analysis reproduces byte-identically | §I C4; §IV-E–G; §V-B; §VI-A | all | AUD; `PROVENANCE_SHA256_FINAL.json`; `reports/x2/final/FINAL_CLOSEOUT.md` | 4/4 qualified; 14/14 gates × 16 cells | Record | — |

## 2. Every number in the Abstract and Conclusion

| Number | Where | Source | Value at full precision |
|---|---|---|---|
| 1.57× (earlier study) | Abstract, §IX | V5; OPJ `v5 A (L=200).ratio` | 1.5651 |
| 544 arm runs, 272 attack/control seed pairs | Abstract | AUD `cells.*.rows` | 4 × (48 + 48 + 20 + 20) = 544; 544 / 2 = 272 |
| Cap 8, cap 32, threshold 1.25, margins [0.8, 1.25] and [0.9, 1.1] | Abstract, §IX | PROT §6 | design constants |
| 1.075–1.079 | Abstract, §IX | AN `H1.primary.ratio` | 1.07467 – 1.07915 |
| [1.033, 1.124], the envelope of the four 95% CIs | Abstract | AN `H1.primary.ci95` | min lower 1.03304 (g1m0), max upper 1.12402 (g1m1) |
| 83–93% | Abstract, §IX | DESC contrasts | 83.05% – 93.05% |
| 5–16 ms | Abstract, §IX | DESC `added_user_ttft_ms` | 5.45 – 16.36 |
| 2.0% vs 10.7% of the window at the cap | Abstract, §IX | OPJ attack `gw_saturation_fraction` | 0.01983 vs 0.10707 |
| 6.2 vs 57.7 ms victim queue | Abstract | OPJ attack `victim_gateway_queue_mean_ms` | 6.193 vs 57.651 |
| 1.08× (X2) | §IX | AN g0m0 `H1.primary.ratio` | 1.0772 |

## 3. Design, setup and integrity claims

| ID | Claim | Section | Source | Value | Status |
|---|---|---|---|---|---|
| D1 | 544 arm runs present and paired (272 pairs); 14/14 gates in 16/16 cells; no reruns; no missing values; cache resets verified; engine counters 544/544; one server start per platform's main cells | §VI-A; §V-F | AUD `platforms.<p>.cells.<c>.{rows,gates,gates_failed_any_severity,missing_inputs,engine_counters}` and `main` | as stated | Record (outcome-blind audit) |
| D2 | Snapshots 544/544; 0 failed; 2 of 48 g0m1 X2a arms flagged | §VI-A; §VIII "Network and measurement effects" | AUD `snapshots`; AN `host` | as stated | Record |
| D3 | All four platforms passed Phase 1, Q0 and Q1 | §V-B | QUAL; PROT §4.3 | status `pass` ×4 | Record |
| D4 | Nominal L = 205, 215, 10, 10 tok/s; ρ_ctl 0.408, 0.418, 0.423, 0.426; the rule is "closest to 0.43" | §V-C; Table IV; Fig. 3 | RATES `low`, `inputs.<L>.rho_ctl` | as stated | Record |
| D4b | Realized main-stage loads 204.8/205.3, 215.5/216.0 and 10.7/10.7 tok/s (control/attack). They differ from nominal because request counts are integers: N_D = round(LT/320), N_S = round(320 N_D/128) | §IV-B, §IV-C; §V-C; Tables IV, IX | OPJ `offered_tok_s`; `scripts/build_v5.py:count`; `src/quotashift/scenario.py:_token_matched_fixed_control` | e.g. L4: 4 × 320 / 120 = 10.67 | Design / Record |
| D5 | Main-stage control ρ 0.422–0.431 (3090) and 0.470–0.472 (L4), against calibration 0.408–0.426 | §VIII "Calibration…" | OPJ; RATES | as stated | Descriptive |
| D6 | Serving template: vLLM 0.17.1, fp16, max_model_len 4096, GPU memory 0.80, prefix caching, max_num_seqs 256, max_num_batched_tokens 2048, plus the Mistral format flags | §V-A; Table IV | `scripts/x1_g0_server.sh`; `infra/terraform/variables.tf`; run manifests | as stated | Record |
| D7 | Model revisions `a09a3545` and `c170c708`, server-reported in every run | §V-A | AUD `platforms.<p>.revision` and cell `revision` | as stated | Record |
| D8 | Token matching: 77 × 320 = 24,640 vs 192 × 128 = 24,576 (L = 205); 4 × 320 = 10 × 128 = 1,280 (L = 10) | §IV-C | OPJ `competitor_authorized_tokens`, `competitor_offered` | as stated | Design |
| D9 | Victims: 3 × Poisson 0.3 req/s, log-normal prompts (median 64), 64 output tokens, SLOs 2 s and 30 s, ≈108 victim requests per arm | §IV-C | scenario YAMLs; OPJ `victim_offered` = 108.3 | as stated | Design |
| D10 | Stratified arrival law; the iid N = 4 coverage pass probability is 0.43 | §IV-C | `PROTOCOL_X2_AMENDMENT_A2.md` §1–2 | as stated | Design (amendment) |
| D11 | Mistral `/tokenize` miscounts under concurrency; the generation path equals the sequential count 212/212; A3 uses a sequential counter; 0 mismatches in main cells | §V-D | `PROTOCOL_X2_AMENDMENT_A3.md`; cell gate `planned_vs_reported_tokens` | as stated | Record |
| D12 | The A4 wired link overlays only `backend_url` | §V-A | `PROTOCOL_X2_AMENDMENT_A4.md` §2; AUD `a4_transport` | — | Record |
| D13 | The A5 stops came before traffic; A6 corrects only the flag check; g0m1 was run fresh ≈6 h later | §V-E; §VIII "Operational deviations" | `PROTOCOL_X2_AMENDMENT_A5.md`, `_A6.md`; AUD `authorizations` | — | Record |
| D14 | The G0 operator saw the G1 descriptive summaries; all analysis quantities were pinned beforehand | §VIII "Operational deviations" | AUD; `ANALYSIS_SPEC_VERIFICATION.md` §4 | — | Record |
| D15 | Arm order alternates by seed | §V-F | cell `manifest.json` `arm_order` | — | Record |
| D16 | Seed 23000 timeline: 0 victims queued > 1 ms in either arm; competitor mean hold 5.20 s (D) vs 1.34 s (S), ratio 3.9 | Fig. 2 (panel titles are generated); §VII-C (Measured iii) | RAW23000 via `make_assets.py:fig_timeline` | as stated | Descriptive (one seed, illustrative) |
| D17 | Order of work: spec verification, then the outcome-blind audit, then the frozen analysis; byte-identical reproduction | §IV-G | `ANALYSIS_SPEC_VERIFICATION.md`; AUD; `PROVENANCE_SHA256_FINAL.json` | — | Record |
| D18 | Earlier study: C = 32 ratio 0.993 (equivalent) and direct path 0.997; its higher-load cell had control ρ 0.72 and an A/A noise floor above the threshold | §I "What is unresolved"; §VII-C | V5 §3.2, §4.1; OPJ `v5 B (L=400)` | as stated | Prior study record |

## 4. Background claims (literature)

All 39 entries in `references.bib` were checked against usenix.org `citation_*` metadata, Crossref or OpenAlex; the
source is noted above each entry. The ten entries added in this revision were verified on 2026-12-01.

| ID | Claim | Section | Citation(s) |
|---|---|---|---|
| B1 | Prefill and decode; the KV cache | §I, §II | `vaswani2017attention`, `pope2022scaling` |
| B2 | Continuous batching; PagedAttention; other engines | §I, §II | `yu2022orca`, `kwon2023pagedattention`, `zheng2024sglang`, `holmes2024fastgen` |
| B3 | Mitigations for phase interference | §II | `agrawal2024sarathi`, `zhong2024distserve`, `patel2024splitwise` |
| B4 | TTFT and token-latency metrics | §II | `zhong2024distserve`, `liu2024andes` |
| B5 | Token-weighted fairness (VTC) and its fair-queueing ancestry | §I, §II, §VII-C | `sheng2024fairness`, `demers1989fair` |
| B6 | Admission control and SLO-aware serving | §II | `crankshaw2017clipper`, `romero2021infaas`, `gujarati2020clockwork`, `li2023alpaserve`, `patke2024qlm`, `sun2024llumnix`, `liu2024andes` |
| B7 | Output-length-aware scheduling | §I, §II, §VII-C | `zheng2023response`, `jin2023s3`, `fu2024ltr`, `wu2023fastserve` |
| B8 | Shared-infrastructure interference and tail latency | §II | `dean2013tail`, `li2014tales`, `leverich2014reconciling`, `lo2015heracles` |
| B9 | Queueing: Little's law; waiting depends on variability, not only on utilization | §I, §II, §VII-B | `little1961proof`, `kingman1961single`, `harcholbalter2013performance` |
| B10 | Fragility of performance measurement | §I, §II, §VII-C | `mytkowicz2009wrong`, `kalibera2013rigorous`, `hoefler2015benchmarking`, `maricq2018taming` |
| B11 | Preregistration, TOST and Holm | §II, §III, §IV-F | `nosek2018preregistration`, `schuirmann1987tost`, `lakens2017equivalence`, `holm1979simple` |

## 5. Known gaps (not claimed in the manuscript)

- No load dose-response in X2: one operating point per platform.
- No i.i.d.-arrival main arm, so the arrival-timing explanation (C3c) is untested.
- No model × GPU interaction test; GPU is confounded with host, network path and runner.
- Per-victim engine queueing is not identifiable from the engine-global histogram.
- The H2/H3 equivalence margin is wider than the X2a effect, so "smaller than at C = 8" rests on descriptive contrasts.
- The design recommendations in §VII-C were not evaluated as interventions.

## 6. Replication framing and positioning (added in the submission-readiness revision)

| ID | Claim | Section (full / submission) | Source | Value | Status |
|---|---|---|---|---|---|
| F1 | A2 changed only competitor arrival times. Request counts, authorized tokens, ids, prompts, shapes, victims, caps and seeds are identical to the pre-A2 frozen files | Abstract; §I "Not an exact replication" / §I "This study"; §III "What X2 replicates" | `docs/X2_AMENDMENT_A2_REVIEW.md` §2 (136/136 per check), §4; `PROTOCOL_X2_AMENDMENT_A2.md` §2 | as stated | Design (amendment record) |
| F2 | A2 changed the estimand, as recorded before any A2 data existed | §I; §III; §IV-C | A2 review §4 | — | Record |
| F3 | Kept relative to v5's H1 cell: gateway design, victims, shapes, endpoint, decision rules, vLLM 0.17.1, and the model/GPU class on g0m0. Changed: arrival law, seeds (24 vs 10), load selection (205 vs 200 tok/s on g0m0), instrumentation and qualification, date and server instance, three added platforms | §III "What X2 replicates" | `docs/PROTOCOL_V5.md` §2 (lines 78–99); `docs/PROTOCOL_X2_DRAFT.md` §1–§3, §6; OPJ `n_seeds`, `offered_tok_s` | as stated | Design / Record |
| F4 | v5's own H1 was supported at p = 0.030, with a 95% lower bound of 1.236 (10 seeds) | §III; §VII-A | `docs/RESULTS_V4_V5.md` line 92 (p = 0.0298); OPJ `v5 A (L=200).ratio.ci95[0]` = 1.2362 | as stated | Prior confirmatory (v5) |
| F5 | v5's qualitative pattern reappeared (descriptively); its magnitude did not; the gap cannot be attributed to the arrival law or to any single factor | Abstract; §I Results; §VI-B; §VII-A; §IX | combines C1a–C1d, C2a–C2b, C3a–C3c | — | Mixed: confirmatory (H1–H4) + descriptive (R > 1) + **no causal claim** |
| N1 | Positioning table: what each line of work establishes and what this paper adds | §II, Table I | `references.bib` (all 39 verified); `NOVELTY_GAP_ANALYSIS.md` | — | Literature summary (no data) |
| N2 | "We are not aware of a controlled measurement …" (the gap statement) | §I; §II "The gap" | `NOVELTY_GAP_ANALYSIS.md` §2 | — | Hedged positioning claim, within the cited literature |

**What the submission version omits, and where it is retained.** The submission version keeps every H1–H4
decision, both margins, the verdict and every number in §2 above. What it omits is retained in the full-length
version and the repository:
- the A3 diagnostic count (212/212);
- the A5 stop details and the NVIDIA driver version;
- calibration Fig. 3;
- the model × GPU table, whose quotient range 0.998–1.004 is still stated in the submission text;
- the "Measuring small effects" paragraph;
- Fig. 1(b).

