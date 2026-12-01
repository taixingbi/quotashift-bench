# v5 vs X2 operating points: a descriptive comparison on identical definitions

**Date:** 2026-11-30.
**Authorization:** the owner's "Final Research Closeout", P2.
**Data:** `V5_X2_OPERATING_POINT.json` and `tables/v5_x2_operating_point.csv`, produced by
`scripts/x2_v5_operating_point.py`. Every value is computed from frozen per-run records. **No new data and no tests.**

## 1. Definitions (identical for both studies)

| Quantity | Definition |
|---|---|
| Offered competitor load | `competitor_authorized_tokens / window_s` (tok/s), per arm |
| Slot demand ρ | X2's frozen rule (`x2_select_rates.control_slot_demand`): Σ over all requests (t_terminal − t_sent) / (8 × 120 s), applied unchanged to both arms of v5 and X2 runs |
| Gateway occupancy | `gw_inflight_mean`, and `gw_saturation_fraction` (the fraction of the window with all 8 slots busy) |
| Burstiness | coefficient of variation of competitor inter-arrival gaps in the frozen trace |
| Cell ratio | geometric mean of the per-seed victim user-TTFT ratio, attack/control: the frozen endpoint (`classify_cell`) |

Both studies use the same request shapes (D 64/256, S 64/64), 120 s arms, a gateway cap of 8, three Poisson victim
tenants at 0.3 req/s each (`build_x2` imports `build_v5`), and the same endpoint.

## 2. Results (means over seeds; D vs S, gateway C = 8)

| Cell | Platform | n | Load (tok/s) | Competitor requests, ctl / att | ρ, ctl / att | Mean in-flight, ctl / att | Time at cap, ctl / att | Victim gw-queue, ctl / att (ms) | Arrival-gap CV | **Ratio [95 % CI]** |
|---|---|---|---|---|---|---|---|---|---|---|
| **v5 A (L = 200)** | Qwen · RTX 3090 | 10 | 200 | 188 / 75 | **0.433 / 0.576** | 3.44 / 4.44 | 0.019 / **0.107** | 3.3 / **57.7** | **0.99** | **1.565** [1.236, 1.982] |
| v5 B (L = 400) | Qwen · RTX 3090 | 10 | 400 | 375 / 150 | 0.722 / 1.003 | 5.74 / 7.49 | 0.292 / 0.836 | 99 / 3,616 | 0.99 | 18.1 [12.5, 26.2] |
| **X2a g0m0** | Qwen · RTX 3090 | 24 | 205 | 192 / 77 | **0.422 / 0.572** | 3.34 / 4.40 | 0.003 / **0.020** | 1.0 / **6.2** | **0.41** | **1.077** [1.038, 1.118] |
| X2a g0m1 | Mistral · RTX 3090 | 24 | 216 | 202 / 81 | 0.431 / 0.589 | 3.41 / 4.54 | 0.003 / 0.024 | 0.9 / 5.4 | 0.41 | 1.075 [1.038, 1.112] |
| X2a g1m0 | Qwen · L4 | 24 | 10.7 | 10 / 4 | 0.470 / 0.492 | 3.66 / 3.79 | 0.036 / 0.049 | 26.4 / 40.7 | 0.46 | 1.075 [1.033, 1.119] |
| X2a g1m1 | Mistral · L4 | 24 | 10.7 | 10 / 4 | 0.472 / 0.495 | 3.67 / 3.81 | 0.037 / 0.051 | 27.4 / 42.2 | 0.46 | 1.079 [1.036, 1.124] |

The arrival-gap CV is shown for the control arm; the attack arm is within ±0.02.

## 3. What is measured, and what is not

**Measured, on the same model and GPU (v5 Stage A vs X2a g0m0):**
1. **The operating points are comparable in load and in mean occupancy.** Load is 200 vs 205 tok/s. Slot demand is
   0.433 vs 0.422 (control) and 0.576 vs 0.572 (attack), and the mean in-flight slots are nearly identical.
   - So X2 did **not** test a lighter load than the v5 cell that produced 1.565×.
   - v5 Stage B (L = 400, ρ ≈ 0.72) is a higher-load point that X2 has no counterpart for.
2. **They differ in competitor burstiness and cap saturation.**
   - The arrival-gap CV is 0.99 in v5, with N iid uniform arrivals per arm, against 0.41 in X2, where A2 places one
     stratified arrival per window slot.
   - At the same mean occupancy, the attack arm spends 10.7 % of the window with all 8 slots full in v5, against 2.0 %
     in X2.
   - The victim gateway queue in the attack arm is 57.7 ms in v5 against 6.2 ms in X2.
3. **Other differences that cannot be separated here:**
   - the date and the server instance;
   - the baseline control TTFT (85 vs 67 ms);
   - the realised victim count (112 vs 108 per arm);
   - n (10 vs 24 seeds).

**Not tested, and not claimed:**
- whether the A2 arrival law *causes* the smaller X2 effect. X2 contains no iid-uniform main arm, and the factors in
  item 3 are confounded with it;
- whether the effect would exceed 1.25× under A2 at higher load. X2 has a single load point.

**The pre-existing position.** The A2 review (`docs/X2_AMENDMENT_A2_REVIEW.md` §4, before any A2 main data) already
states that A2 changes the estimand and that X2-A2 and v5 magnitudes are not directly comparable. The data above are
consistent with that caution. They are not evidence for a causal mechanism.

## 4. Consequence for the paper

- **Remove:** "the X2 effect is smaller because X2 tested a moderate load."
- **Replace with:** at the same model, GPU, offered load and mean slot demand as v5's H1 cell, X2's competitor arrivals
  were stratified (A2) rather than iid. Its attack arm saturated the gateway cap about 5× less often, and its effect
  was 1.08× rather than 1.57×. Whether the arrival law accounts for the difference was not tested.
- **Keep:** a pre-registered comparison of arrival laws at fixed load as the natural follow-up. Do not present it as a
  finding.
