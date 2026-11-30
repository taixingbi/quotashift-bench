# X2 frozen analysis specification: verification before any outcome access

**Recorded 2026-11-30, about 18:05 EST, before the frozen analysis was run.** *Correction (added afterwards): the actual
commit time is 17:58:45 EST (`d816c19`). The frozen analysis started at 17:58:53 EST, after that commit had been pushed.* It is committed together with the outcome-blind evidence audit
(`FINAL_EVIDENCE_AUDIT.json`), so the order is on record: the specification is locked and the evidence audited, then the analysis
runs. No outcome value (TTFT, ratio, SLO, p-value) had been read when this file was written.

## 1. Sources and pins

| Artifact | SHA-256 (prefix) | Pinned by | Status |
|---|---|---|---|
| `docs/PROTOCOL_X2_DRAFT.md` (rev 2, section 6) | `424bba95804e40cd` | X2 Freeze Commit 1 (`experiments/x2/FROZEN_SHA256.json`, 2026-11-25) | match |
| `scripts/x2_analysis.py` | `ef5a0c328f0b6e6e` | X2 Freeze Commit 1 | match |
| `scripts/build_x2.py` (cells, seeds, platforms) | `3c62db334e238c9f` | X2 Freeze Commit 1 | match |
| `scripts/v5_analysis.py` (imported statistics) | `d894baae9f50d74c` | v5 freeze (`experiments/v5/FROZEN_SHA256.json`), re-verified by `pin_x2.py` | match |
| `scripts/v4_posthoc_slot_time.py`, `scripts/v5_fcfs_predictions.py` (imports of v5_analysis) | `906d841b…`, `b32e10aa…` | v5 freeze | match |

- `pin_v5`, `pin_x2`, `pin_x2_a3` (which re-verifies A2, X1 and A1), `pin_x2_a4`, `pin_x2_a5` and `pin_x2_a6` all pass `--check`.
- **No amendment changed the analysis.**
  - A2 (§3) lists the 1.25 threshold, the hypotheses, the tests and the analysis code as unchanged.
  - A3 (§3, items 1–7) and A4 (§4) say the same.
  - A5 and A6 are operational only.

## 2. The specification as frozen (what will be run, unchanged)

**Endpoint.**
- For each seed *s*, ℓₛ = log(mean victim user-facing TTFT, attack arm) − log(the same, control arm).
- Victims are the completed, post-warm-up victim requests.
- Seeds are paired across the two arms (`x2_analysis.load_cell`).

**Cell validity (frozen v5 §4).**
- **E:** every fail-severity gate passed; competitor completion ≥ 0.95; victim censoring ≤ 0.05, in both arms.
- **Vb:** control-arm victim SLO success ≥ 0.95.
- **Strata:**
  - `E&Vb` means every seed is E and every seed is Vb;
  - `notE` means any seed is not E; the whole cell is invalid and no seed is dropped;
  - `E&notVb` otherwise.
- A test is *evaluable* only if all of these hold: the platform is admissible (qualification pass), platform identity
  passes, server identity holds (one server start for all four cells), and the stratum is `E&Vb` (H4: not `notE`).

| ID | Claim (platform p, its own low point) | Cell, n | Test | Multiplicity | Decision |
|---|---|---|---|---|---|
| **X2-H1 (primary)** | D vs S at C = 8 exceeds 1.25 | X2a, 24 | one-sided t of mean ℓ > log 1.25 (`p_superiority`) | **Holm over the 4 platforms**, α = 0.05; p = 1 if not evaluable | supported iff the Holm rejection holds and the cell is evaluable |
| X2-H2 | D vs S on the direct path equivalent within [0.8, 1.25] | X2c, 10 | TOST (`p_tost`) | Holm over 8 = 4 × H2 + 4 × H3 | equivalent iff the Holm rejection holds and the cell is evaluable |
| X2-H3 | D vs S at C = 32 equivalent within [0.8, 1.25] | X2d, 10 | TOST | same family of 8 | as for H2 |
| X2-H4 | At C = 8: victim backend TTFT ratio within [0.9, 1.1] **and** engine queue negligible | X2a | TOST on the backend log ratio, p < 0.05 (own criterion, no multiplicity), **and** every arm's engine queue has mean ≤ 10 ms with all observations ≤ 0.3 s | none | holds iff both parts hold |

- **Per platform:** the platform *replicates* iff H1 is supported **and** H2, H3 and H4 hold on it.
- **Verdict:**
  - **REPLICATES** iff ≥ 3 of 4 platforms replicate;
  - **REPLICATES-ON-k** (k = 1, 2) is descriptive;
  - otherwise **NOT REPLICATED AT THIS POWER**.
- "H1 not supported" is never reported as absence of the mechanism, and an inadmissible platform is never evidence.

**Reported for every cell, descriptively** (frozen `classify_cell`, `attack_slo_degradation`, `threshold_above_noise`):
- the geometric-mean ratio exp(mean ℓ), with its 95 % and 90 % t-intervals;
- the classification (`supported_increase` / `supported_decrease` / `equivalent` / `inconclusive`);
- the paired attack − control victim SLO difference with its 95 % CI;
- X2b's noise-floor check (log 1.25 > 2 × the A/A-ind 95 % half-width);
- host boundary-snapshot counts.

**No interim looks.** The analysis refuses to run unless every expected cell of every admissible platform is present.
The audit shows all 16 present.

## 3. Ambiguity review: none blocking

| Point | Resolution (from the frozen text and code, not from data) |
|---|---|
| The owner's request says "paired victim user TTFT ratio" | Identical to ℓ above: the per-seed log ratio of arm means; the ratio is reported as exp(mean ℓ) |
| The owner's request names "C8 vs C32" and "gateway vs direct" | The confirmatory forms are H3 (C = 32 equivalence) and H2 (direct equivalence), each against the platform's own control. A direct X2a-vs-X2d or X2a-vs-X2c contrast is **not** pre-registered; it is reported descriptively, with no p-value |
| "Model × GPU interpretation" | No pre-registered interaction test exists. Descriptive only |
| X2b (A/A-ind) role | Protocol §6: the "noise floor" for H1. In the frozen code it is reported (`threshold_above_noise`), not a gate on H1. It is reported as such and not promoted to a gate |
| H4 multiplicity | Protocol: "own criterion"; code: unadjusted p < 0.05. Applied as frozen |
| CIs for H1 | The frozen test is one-sided. The two-sided 95 % CI from `classify_cell` is reported descriptively alongside it |

## 4. Provenance notes recorded before the analysis

- **Earlier G1 descriptive summaries.** `reports/x2_a2/A2_MAIN_g1m0_DESCRIPTIVE.md` (`ec0bf6d`, 2026-11-26) and
  `A2_MAIN_g1m1_DESCRIPTIVE.md` (`7ae04c3`, 2026-11-27) were committed after each G1 main stage, labelled "descriptive
  summary (no tests)".
  - They predate the G0 data collection.
  - No hypothesis, threshold, test, family, seed, n or rate rule changed after them: all are pinned by X2 Freeze 1
    (2026-11-25) or the A2 freeze.
  - The later amendments (A3 counting, A4 transport, A5/A6 operations) change no analysis quantity.
  - This is disclosed as a threat to validity: the G0 operator was not blind to the G1 descriptive outcomes.
- **Host flags.** g0m1 X2a has 2 of 48 boundary snapshots at status `flag`; no snapshot in any cell is `fail`. The frozen
  analysis reports the snapshot counts; it does not exclude on them, and none is excluded here.
