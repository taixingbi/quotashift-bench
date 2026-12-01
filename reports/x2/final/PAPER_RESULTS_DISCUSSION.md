# X2 cross-platform replication: draft Results and Discussion (paper-ready)

*Draft text for the paper. Numbers come from `reports/x2/ANALYSIS_X2.json` (confirmatory, frozen analysis) and
`reports/x2/final/DESCRIPTIVE_X2.json` (descriptive). Figures: `figures/fig1_forest_ttft_ratio.png` and
`figures/fig2_x2a_decomposition.png`.*

---

## Results

### Evidence and analysis integrity

All four platforms of the pre-registered 2 × 2 design passed qualification and completed calibration and the main
stage with no reruns:

| Platform | Model | GPU |
|---|---|---|
| g0m0 | Qwen2.5-7B-Instruct | RTX 3090 |
| g0m1 | Mistral-7B-Instruct-v0.3 | RTX 3090 |
| g1m0 | Qwen2.5-7B-Instruct | NVIDIA L4 |
| g1m1 | Mistral-7B-Instruct-v0.3 | NVIDIA L4 |

- **Completeness and validity.** Every one of the 544 main runs (68 paired seeds × 2 arms × 4 platforms) passed all
  14 validity gates. Every block had a verified prefix-cache reset. Each platform's main cells ran on a single server
  instance.
- **Order of work.** The analysis specification and an outcome-blind evidence audit were committed before any
  outcome was examined. The frozen analysis code was then run unchanged.
- **Operating points.** Each platform's own calibration selected a low operating point at a realised control slot
  demand of ρ = 0.41–0.43. That is 205 and 215 tok/s of competitor load on the RTX 3090, and 10 tok/s on the L4.
  - In the main stage's control arms, ρ was 0.42–0.43 on the RTX 3090 and 0.47 on the L4.
  - Main-stage competitor arrivals were stratified, one per window slot (amendment A2), which differs from the
    independent uniform arrivals used in calibration and in v5.

### Primary hypothesis

The primary hypothesis (X2-H1) was that decode-heavy competitors (D) raise victim user-facing TTFT **by more than
1.25×** relative to short competitors (S) under identical token budgets at a binding gateway cap (C = 8).

- **It was not supported on any platform.** One-sided t-tests against 1.25 gave p > 0.9999 on all four, and Holm
  correction over the four platforms rejected none (Table 1).
- **The observed ratio was 1.075–1.079×** (Table 1; Figure 1, left panel).
- **The 95 % intervals both exclude 1.0 and lie below 1.25** on every platform.
- **The 1.25× threshold was resolvable at this sample size.** The A/A-independent control at C = 8 (X2b) gave ratios
  of 0.995–1.007, and log 1.25 exceeded twice its 95 % half-width on every platform.

**Table 1. Confirmatory results.**

| Platform | X2a ratio, C = 8 [95 % CI] | H1 (> 1.25, Holm-4) | X2c direct [95 % CI] | H2 equiv. (Holm-8) | X2d C = 32 [95 % CI] | H3 equiv. (Holm-8) | Backend ratio, C = 8 | H4 |
|---|---|---|---|---|---|---|---|---|
| Qwen · 3090 | 1.077 [1.038, 1.118] | ✗ | 1.006 [0.997, 1.016] | ✓ | 1.002 [0.990, 1.015] | ✓ | 1.006 | ✓ |
| Mistral · 3090 | 1.075 [1.038, 1.112] | ✗ | 1.005 [0.994, 1.017] | ✓ | 1.004 [0.995, 1.014] | ✓ | 1.014 | ✓ |
| Qwen · L4 | 1.075 [1.033, 1.119] | ✗ | 0.999 [0.983, 1.015] | ✓ | 0.998 [0.983, 1.013] | ✓ | 1.008 | ✓ |
| Mistral · L4 | 1.079 [1.036, 1.124] | ✗ | 1.006 [0.995, 1.018] | ✓ | 1.007 [0.998, 1.016] | ✓ | 1.010 | ✓ |

- **Ratios** are geometric means over seeds of attack/control victim mean user TTFT. n = 24 seeds for X2a and 10 for
  X2c and X2d.
- **Tests:**
  - H1 is a one-sided t-test against log 1.25;
  - H2 and H3 are TOST within [0.8, 1.25], Holm over 8, with every p ≤ 8.5 × 10⁻¹¹;
  - H4 is a backend-TTFT TOST within [0.9, 1.1] (every p ≤ 3.8 × 10⁻¹⁷) combined with a negligible engine queue.
- **Verdict:** NOT REPLICATED AT THIS POWER (0 of 4 platforms).

### Secondary hypotheses

The secondary hypotheses held on every platform:
- **H2.** Without the gateway (direct to vLLM), D and S were equivalent within [0.8, 1.25]: ratios 0.999–1.006.
- **H3.** With a non-binding cap (C = 32), they were equivalent: ratios 0.998–1.007.
- **H4.** At C = 8, victim backend TTFT was equivalent within [0.9, 1.1] (ratios 1.006–1.014), and the engine queue was
  negligible in all 48 arm runs per platform.

Because H1 failed, no platform met the pre-registered replication criterion: H1 ∧ H2 ∧ H3 ∧ H4 on at least 3 of 4
platforms. The frozen verdict is **NOT REPLICATED AT THIS POWER**.

### Descriptive analyses

These analyses were not pre-registered and carry no hypothesis tests.

- **Where the delay comes from.** At C = 8 the added victim TTFT was +5.4 to +5.6 ms on the RTX 3090 and +15.5 to
  +16.4 ms on the L4. Of this, 83–93 % was added waiting in the gateway's FCFS queue, while backend TTFT rose by only
  0.4–1.6 ms (Figure 2).
- **Contrast with the control conditions.** The C = 8 effect was larger than both the C = 32 effect (ratio of ratios
  1.070–1.078) and the direct-path effect (1.069–1.076). Every Welch 95 % interval excludes 1.
- **Model and GPU.** The relative effect was nearly invariant across model and GPU. The X2a ratios spanned 0.0045, and
  the model and GPU contrasts were within ±0.4 %. The absolute effect scaled with each platform's baseline TTFT,
  which is about 2.8× higher on the L4.
- **Victim SLO.** Victim SLO success was at or near its ceiling on all platforms (≥ 0.997 in both arms), so it did not
  separate the arms.

---

## Discussion

**A consistent mechanism, a smaller magnitude.**
- **What X2 confirms.** It confirms, on four independently qualified and self-calibrated model × GPU platforms, the
  *structure* of the QuotaShift interference mechanism:
  - with authorized token budgets held identical, a decode-heavy competitor raises co-tenant TTFT only when it can
    hold a binding gateway concurrency cap;
  - the added delay is queueing at the gateway, not GPU contention;
  - it vanishes with a non-binding cap or without the gateway.

  These conditions were pre-registered as equivalence and mechanism hypotheses (H2–H4), and all held on every
  platform.
- **What X2 does not confirm.** It does not confirm the *magnitude* we pre-registered. At each platform's
  calibration-selected load (ρ ≈ 0.43), with stratified competitor arrivals, the effect was about 1.08×, not above
  1.25×.
- **Reporting the negative result.** We report this as a negative result for the primary hypothesis. Per the
  protocol, it is not evidence that the mechanism is absent; the descriptive evidence points the other way. Nor is it
  a power failure in the usual sense: the intervals are narrow and exclude 1.25.

**Relation to the original effect.**
- **The comparison.** The original (v5) measurement found 1.57×. The X2 platform with the same model and GPU found
  1.08×, at essentially the same offered load (205 vs 200 tok/s) and the same gateway slot demand (ρ 0.42 vs 0.43 in
  the control arm, 0.57 vs 0.58 under attack). The smaller X2 effect therefore cannot be attributed to a lighter load.
- **The measured difference** is how the competitor's requests arrived.
  - v5 drew them independently and uniformly over the window, so they clumped.
  - X2's main stage spread them one per window slot. This was adopted (amendment A2) to guarantee window coverage, not
    as an attacker model.
  - At equal mean occupancy, the X2 attack arm saturated the gateway cap during 2 % of the window, against 11 % in v5,
    and victims queued at the gateway for 6 ms, against 58 ms.
- **What we do not claim.** This is consistent with burst-driven slot saturation driving the interference, but we did
  not test it. X2 contains no independent-arrival main arm, and the two studies also differ in date, server instance
  and baseline latency.
- **Comparability.** As stated when A2 was adopted, the two arrival laws define different estimands, so the v5 and X2
  magnitudes are not directly comparable.
- **A natural follow-up** is a pre-registered comparison of arrival laws, and of load, at a fixed slot demand.

**Generality.**
- **Relative effect.** The relative effect was strikingly homogeneous across two model families and two GPU classes,
  differing by under 0.5 %.
- **Absolute effect.** The absolute penalty scaled with the platform's baseline latency.
- **A possible reading** is that the interference depends mainly on the gateway's admission dynamics at a given slot
  demand, rather than on the model or the accelerator.
- **Caveat.** The GPU comparison is a whole-platform comparison: GPU, host, network path and runner differ together,
  and only the model factor is cleanly crossed.

**Practical implication.**
- **Size of the penalty.** At this load, with competitor requests evenly spread in time, an adversary restricted to
  an identical authorized budget can impose only a small TTFT penalty (about 8 %, a few to about 16 ms) through request
  shape alone, and only through a binding gateway cap. v5's larger effect at the same load, with bunched arrivals,
  suggests that arrival timing matters; that remains to be tested.
- **SLO.** Victim SLO attainment was unaffected at this load.
- **Operators.** Operators who size concurrency caps so they rarely bind, or who route latency-sensitive tenants
  around a shared FCFS cap, should not expect this vector to matter at comparable load. Whether it matters near
  saturation remains open.

**Limitations.**
1. One operating point per platform, under one competitor arrival law (stratified, A2). The X2 estimand differs from
   v5's.
2. Platform factors are confounded with GPU.
3. Absolute load rates differ 20-fold by design; load is matched on slot demand.
4. The G0 operator was not blind to earlier G1 descriptive summaries. All analysis quantities were frozen beforehand.
5. G0 stages ran under a documented operational pre-authorization amendment (A5, corrected by A6) that changed no
   measured quantity.
6. The Mistral platforms used a sequential token counter (A3), required by a tokenizer-endpoint artifact.

---

*Not for the paper text: the v5 operating point was verified on 2026-11-30 (`V5_X2_OPERATING_POINT.md`). The earlier
"moderate load" explanation was withdrawn (`FINAL_PAPER_STATISTICAL_REVIEW.md`, D1 and D2). The arrival-law reading
above is labelled as untested and must stay so.*
