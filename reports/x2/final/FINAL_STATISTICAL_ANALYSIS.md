# X2 final statistical analysis: four platforms

**Date:** 2026-11-30.
**Authorization:** the owner's "QuotaShift X2 — Final Analysis Authorization" (Phases 3 and 4).
**Sources:**
- **Confirmatory:** `reports/x2/ANALYSIS_X2.json` / `.md`, produced by the frozen, pinned `scripts/x2_analysis.py`, run
  unchanged.
- **Descriptive:** `reports/x2/final/DESCRIPTIVE_X2.json` and `tables/`, `figures/`, produced by
  `scripts/x2_final_descriptive.py` (new, not pre-registered, using only the frozen loaders and frozen v5 helpers).

**Order of work:**
1. Specification verified (`ANALYSIS_SPEC_VERIFICATION.md`).
2. Outcome-blind evidence audit, PASS (`FINAL_EVIDENCE_AUDIT.md`), committed at `d816c19`.
3. Frozen analysis.
4. Descriptives.

No outcome was read before step 2 was committed. No exclusion, alternative threshold or re-specification was applied.

## 1. Confirmatory result (frozen analysis)

> **Verdict: NOT REPLICATED AT THIS POWER: 0 of 4 platforms replicate.**
>
> X2-H1, the primary hypothesis (D vs S at gateway C = 8 **exceeds 1.25×**), is **not supported on any platform**:
> Holm over 4 rejects nothing, and every p is above 0.9999.
>
> X2-H2 (direct path equivalent), X2-H3 (C = 32 equivalent) and X2-H4 (backend unchanged, engine queue negligible)
> **hold on all four platforms**.

All 16 tests were **evaluable**, so no p was set to 1 by rule: every platform is admissible, platform and server
identity pass, and every cell is in stratum `E&Vb`.

### 1.1 X2-H1 (primary): family F-H1, Holm over 4 platforms, α = 0.05

| Platform | Model · GPU | n | Ratio (geometric mean) | 95 % CI (two-sided, descriptive) | One-sided p (H₀: ratio ≤ 1.25) | Holm reject | **H1** |
|---|---|---|---|---|---|---|---|
| g0m0 | Qwen · RTX 3090 | 24 | 1.077 | [1.038, 1.118] | > 0.9999 (1 − 9.7e-9) | no | not supported |
| g0m1 | Mistral · RTX 3090 | 24 | 1.075 | [1.038, 1.112] | > 0.9999 (1 − 2.3e-9) | no | not supported |
| g1m0 | Qwen · L4 | 24 | 1.075 | [1.033, 1.119] | > 0.9999 (1 − 3.7e-8) | no | not supported |
| g1m1 | Mistral · L4 | 24 | 1.079 | [1.036, 1.124] | > 0.9999 (1 − 6.9e-8) | no | not supported |

- **Noise floor.** On every platform, the X2b A/A-ind check (`threshold_above_noise`) is **true**: log 1.25 exceeds
  twice the A/A-ind 95 % half-width. The 1.25 threshold is therefore resolvable at this n.
- **Frozen descriptive classification.** For every X2a cell, `classify_cell` gives **"equivalent"**: the 90 % CI lies
  inside [0.8, 1.25].

### 1.2 X2-H2 (direct) and X2-H3 (C = 32): family F-H23, Holm over 8, TOST within [0.8, 1.25]

| Platform | H2: X2c ratio [95 % CI] | TOST p | Holm | **H2** | H3: X2d ratio [95 % CI] | TOST p | Holm | **H3** |
|---|---|---|---|---|---|---|---|---|
| g0m0 | 1.006 [0.997, 1.016] | 6.0e-13 | reject | equivalent | 1.002 [0.990, 1.015] | 8.2e-12 | reject | equivalent |
| g0m1 | 1.005 [0.994, 1.017] | 4.8e-12 | reject | equivalent | 1.004 [0.995, 1.014] | 7.5e-13 | reject | equivalent |
| g1m0 | 0.999 [0.983, 1.015] | 8.5e-11 | reject | equivalent | 0.998 [0.983, 1.013] | 5.8e-11 | reject | equivalent |
| g1m1 | 1.006 [0.995, 1.018] | 4.8e-12 | reject | equivalent | 1.007 [0.998, 1.016] | 5.0e-13 | reject | equivalent |

The largest unadjusted p in the family, 8.5e-11, is below the strictest Holm bound, 0.05 / 8, so all eight reject.

### 1.3 X2-H4 (at C = 8: backend TTFT within [0.9, 1.1] and engine queue negligible), own criterion

| Platform | Backend ratio [95 % CI] | TOST p | Engine queue negligible (all 48 arms) | **H4** |
|---|---|---|---|---|
| g0m0 | 1.006 [1.000, 1.012] | 3.7e-20 | yes | holds |
| g0m1 | 1.014 [1.006, 1.022] | 3.8e-17 | yes | holds |
| g1m0 | 1.008 [1.002, 1.013] | 7.5e-21 | yes | holds |
| g1m1 | 1.010 [1.004, 1.016] | 6.0e-20 | yes | holds |

### 1.4 Per-platform conjunction and verdict

| | H1 | H2 | H3 | H4 | Replicates |
|---|---|---|---|---|---|
| g0m0, g0m1, g1m0, g1m1 | ✗ | ✓ | ✓ | ✓ | no (H1) |

Counts: H1 0/4, H2 4/4, H3 4/4, H4 4/4. Replicating platforms: 0. **Verdict: NOT REPLICATED AT THIS POWER.**

**As the protocol requires:** "H1 not supported" is **not** a finding that the mechanism is absent. It means the
pre-registered magnitude criterion, an effect above 1.25× at each platform's own low operating point, was not met.

## 2. Descriptive results (not confirmatory, no p-values)

### 2.1 All 16 cells: Figure 1 (`figures/fig1_forest_ttft_ratio.png`), table `tables/cells_primary.csv`

| Cell | g0m0 | g0m1 | g1m0 | g1m1 |
|---|---|---|---|---|
| X2a D vs S, C = 8 | **1.077** [1.038, 1.118] | **1.075** [1.038, 1.112] | **1.075** [1.033, 1.119] | **1.079** [1.036, 1.124] |
| X2b A/A-ind, C = 8 | 1.002 [0.992, 1.012] | 1.007 [1.000, 1.015] | 0.995 [0.966, 1.025] | 0.996 [0.967, 1.025] |
| X2c D vs S, direct | 1.006 [0.997, 1.016] | 1.005 [0.994, 1.017] | 0.999 [0.983, 1.015] | 1.006 [0.995, 1.018] |
| X2d D vs S, C = 32 | 1.002 [0.990, 1.015] | 1.004 [0.995, 1.014] | 0.998 [0.983, 1.013] | 1.007 [0.998, 1.016] |

Each cell is a geometric-mean ratio, attack/control, of victim user TTFT, with a 95 % t-interval over seeds. All 16
cells are in stratum `E&Vb`; the frozen classification is "equivalent" for all 16.

- **X2a.** On every platform the 95 % interval of the X2a ratio **excludes 1.0** and **excludes 1.25**.
  - The X2a ratios lie in **[1.075, 1.079]**, a range of 0.0045 across the four platforms.
  - No other cell's interval lies above 1.0. The closest is the g0m1 X2b A/A control, whose lower bound is 0.9996.
- **No pre-registered test.** No test of "ratio > 1" was pre-registered; this is a descriptive observation.

### 2.2 Where the added delay comes from (X2a): Figure 2, table `tables/x2a_decomposition_ms.csv`

| Platform | User TTFT, control → attack (ms) | Added user TTFT | Added gateway-queue wait | Share from gateway queue | Backend TTFT, control → attack |
|---|---|---|---|---|---|
| g0m0 | 66.6 → 72.1 | +5.6 ms | +5.2 ms | 93 % | 65.5 → 65.9 |
| g0m1 | 68.5 → 73.9 | +5.4 ms | +4.5 ms | 83 % | 67.6 → 68.5 |
| g1m0 | 185.2 → 200.6 | +15.5 ms | +14.3 ms | 92 % | 158.7 → 159.9 |
| g1m1 | 186.0 → 202.4 | +16.4 ms | +14.8 ms | 90 % | 158.7 → 160.3 |

These are arm means over seeds. The added delay sits almost entirely in the gateway FCFS queue; backend TTFT moves by
0.4–1.6 ms (H4).

### 2.3 C = 8 vs C = 32, and gateway C = 8 vs direct (`tables/contrasts_descriptive.csv`)

Both contrasts are ratios of the cell ratios, with Welch 95 % intervals. **Neither is pre-registered, and neither
carries a test.**

| Platform | X2a / X2d (C = 8 vs C = 32) | X2a / X2c (gateway C = 8 vs direct) |
|---|---|---|
| g0m0 | 1.075 [1.035, 1.117] | 1.070 [1.031, 1.111] |
| g0m1 | 1.070 [1.033, 1.109] | 1.069 [1.032, 1.108] |
| g1m0 | 1.078 [1.033, 1.124] | 1.076 [1.032, 1.123] |
| g1m1 | 1.072 [1.028, 1.117] | 1.073 [1.029, 1.118] |

The confirmatory counterparts are H3 and H2. Both hold on all platforms.

X2a, X2c and X2d share seeds 23000–23009, and X2c and X2d share arrival schedules. The Welch intervals treat the cells
as independent, which is a descriptive simplification. *(Added after review D2/§1.8.)*

### 2.4 Model × GPU (descriptive only; no interaction test was pre-registered)

| X2a ratio | RTX 3090 (G0) | L4 (G1) | GPU contrast (L4 / 3090) |
|---|---|---|---|
| Qwen2.5-7B | 1.077 | 1.075 | 0.998 |
| Mistral-7B-v0.3 | 1.075 | 1.079 | 1.004 |
| Model contrast (Mistral / Qwen) | 0.998 | 1.004 | |

- **Relative effect.** Both the model contrasts and the GPU contrasts are within ±0.4 %. The relative effect does not
  visibly depend on model or GPU at matched slot demand.
- **Absolute effect.** The absolute added delay is about 3× larger on the L4: +15–16 ms vs +5–6 ms. This tracks its
  about 2.8× higher baseline TTFT.
- **Confound.** GPU is confounded with host, network path and runner (G0: owned LAN host, wired A4 path; G1: AWS,
  in-VPC). The "GPU contrast" is a contrast of whole platforms.

### 2.5 Secondary outcome: victim SLO success, attack − control (paired)

| Platform | X2a | X2b |
|---|---|---|
| g0m0, g0m1 | 0.000 (SLO = 1.00 in both arms, every seed) | 0.000 |
| g1m0, g1m1 | −0.0012 [−0.0030, 0.0007] | −0.0011 [−0.0028, 0.0006] |

- **The SLO is at its ceiling.** At the low operating point it does not discriminate between arms.
- **The two G1 platforms show the same SLO misses.** They come from distinct runs a day apart, with different TTFT
  values. The same individual victims miss the SLO on the same seeds (for example, X2a seed 23019: 3 of 101 in the
  attack arm). The seeded victim traces are shared by design; this was checked and is not duplicated data.

### 2.6 Operating points: calibration A vs A2 main (owed by the A2 review; added after review D3)

The slot demand ρ (Σ (t_terminal − t_sent) / (8 × 120 s), the frozen `x2_select_rates` definition) is shown for both
stages:

| | g0m0 | g0m1 | g1m0 | g1m1 |
|---|---|---|---|---|
| Calibration A ρ_ctl (A/A-ind S–S, iid arrivals), which selected low | 0.408 | 0.418 | 0.423 | 0.426 |
| A2 main, X2a control arm (stratified arrivals) | 0.422 | 0.431 | 0.470 | 0.472 |
| A2 main, X2a attack arm | 0.572 | 0.589 | 0.492 | 0.495 |

Source: `V5_X2_OPERATING_POINT.json`. On G1 the A2-main control ρ is about 0.05 above calibration A. The A2 review
anticipated a change: ρ includes service time, which depends on concurrency.

## 3. Interpretation

1. **The qualitative signature of the mechanism appears on all four platforms; its pre-registered magnitude does not.**
   This is descriptive and is not part of the confirmatory verdict.
   - Signature on every model × GPU combination:
     - a small TTFT increase for decode-heavy vs short competitors under a binding gateway cap (C = 8);
     - no increase with a non-binding cap (C = 32) or without the gateway;
     - an unchanged backend TTFT, with the added delay located in the gateway queue.
   - Magnitude: about 1.075–1.079×, well below the pre-registered 1.25×. All four 95 % upper bounds are at most 1.124.
2. **Why the confirmatory verdict is negative.** H1 was designed to confirm an effect **above 1.25×**. The design
   expectation was the v5 effect of 1.565× (power 0.94 at τ = 0, 1× noise). That power table assumed v5's iid
   competitor arrivals; X2 main ran under the A2 stratified law (review D2). Under the frozen protocol, at each
   platform's self-calibrated **low** point (ρ_ctl ≈ 0.41–0.43 at calibration, 0.42–0.47 in the A2 main controls),
   the effect is about 1.08×.
   - The verdict wording "at this power" is the frozen label.
   - Strictly, the result is not underpowered for 1.25: the intervals are tight and exclude 1.25. The pre-registered
     magnitude is simply not reached at this operating point.
3. **Consistency.** The across-platform spread of the X2a ratio, 0.0045, is far smaller than each cell's own CI width
   of about 0.08. This is unusually homogeneous; heterogeneity (τ) was a planned threat (protocol §9.6) that did not
   materialise at this operating point.
4. **Relation to v5 (measured differences; causes untested).** *Rewritten after review D1/D2; the earlier "moderate
   load" reading is withdrawn because the frozen data contradict it.*
   - **Same operating point.** On the same model and GPU (Qwen2.5-7B, RTX 3090), v5's H1 cell and X2a g0m0 had
     essentially the same offered load (200 vs 205 tok/s), slot demand (0.433/0.576 vs 0.422/0.572, control/attack)
     and mean gateway occupancy (`V5_X2_OPERATING_POINT.md`).
   - **What differed: the competitor arrival law.** v5 used N iid uniform arrivals; X2 main used A2's stratified
     arrivals (gap CV 0.99 vs 0.41). At equal mean occupancy, the X2 attack arm saturated the cap 2.0 % of the window,
     against 10.7 % in v5, and the victims' gateway queue was 6.2 vs 57.7 ms.
   - **The A2 review's position.** It already stated, before any A2 data, that A2 changes the estimand and that X2-A2
     and v5 magnitudes are not directly comparable.
   - **Not established.** Whether the arrival law causes the smaller X2 effect is not established. X2 has no
     iid-arrival main arm, and the date, server instance and baseline TTFT also differ.
   - **The follow-up.** A pre-registered comparison of arrival laws at fixed load is the natural next study, not a
     finding of this one.
5. **Gateway vs direct, C8 vs C32.** The effect needs a **binding** gateway cap.
   - Removing the gateway (direct) or raising the cap to 32 brings the ratio to within ±1 % of 1. This is confirmed as
     equivalence by H2 and H3 on all four platforms.
   - The descriptive contrasts X2a/X2c and X2a/X2d, about 1.07, carry the full C = 8 effect. They are consistent with
     a gateway-queue mechanism rather than GPU contention, which H4 also supports.

## 4. Threats to validity and limitations

1. **One operating point per platform.** No dose-response in load; the effect size is specific to ρ ≈ 0.43.
   - **Estimand under A2.** The X2 main arms used stratified competitor arrivals. The H1 estimand is the shape effect
     for a competitor whose requests are spread one per window stratum, not v5's iid-arrival competitor (A2 review
     §4). Magnitudes are not directly comparable with v5 (review D2).
2. **Confounded platform factors.** G0 vs G1 differs in GPU, host, OS, network path (wired LAN through the A4
   transport vs in-VPC) and runner. Model is the only cleanly crossed factor.
3. **Absolute rates differ about 20× between GPUs** (205–215 vs 10 tok/s) by design. Load is matched in slot demand,
   not in tokens per second.
4. **Operator not blind.** The G1 descriptive summaries predate G0 data collection. No analysis quantity changed
   afterwards (all are pinned since 2026-11-25), and no stage, n, rate or threshold was chosen after seeing data.
5. **Operational deviations on G0:**
   - two A5 authorizations stopped before any traffic or at a changeover;
   - A6 corrected the changeover check;
   - the inter-stage gaps differ: g0m1 started about 6 h after g0m0 ended.

   No measured block was affected. Each platform qualified on its own freshly started server.
6. **Counting amendments.** The Mistral platforms use the A3 sequential counter. This was validated offline and is
   equivalent in generation; it is a known difference from the Qwen platforms' frozen counter.
7. **Ceiling SLO.** Victim SLO success is about 1.00, so the SLO outcome is uninformative at this load.
8. **Engine queue.** It is measured from engine-global finish-time histograms (the v5 definition); per-victim engine
   queueing is not identifiable.
9. **Host-flag snapshots.** 2 of 48 g0m1 X2a arm snapshots are flagged, with no failures. They are included as frozen.
10. **Raw G0 evidence is local-only** until the owner makes an off-machine backup.
11. **Descriptive add-ons.** The decomposition, Welch contrasts and model × GPU ratios are post-hoc descriptions of
    pre-registered cells. They carry no p-values and no claims of significance.

## 5. Reproducing

```sh
uv sync
uv run python scripts/pin_v5.py --check && uv run python scripts/pin_x2.py --check   # + pin_x2_a3/a4/a5/a6
uv run python scripts/x2_final_audit.py                 # outcome-blind audit -> reports/x2/final/FINAL_EVIDENCE_AUDIT*
uv run python scripts/x2_analysis.py --reports reports/x2 --experiments experiments/x2 --out reports/x2 --force
                                                        # frozen confirmatory analysis -> reports/x2/ANALYSIS_X2.{json,md}
uv run python scripts/x2_final_descriptive.py           # descriptive tables + figures -> reports/x2/final/
uv run python scripts/x2_final_manifest.py --check      # SHA-256 provenance of inputs, code and outputs
```

The raw inputs (`results/x2_*`, `reports/x2/<p>/`) are git-ignored and must be present locally. The G1 inputs are
also in S3. `PROVENANCE_SHA256.json` lists their hashes.
