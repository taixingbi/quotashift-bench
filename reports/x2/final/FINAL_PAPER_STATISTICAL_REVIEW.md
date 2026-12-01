# X2 final statistical and paper review

**Date:** 2026-11-30.
**Authorization:** the owner's "Final Research Closeout", P3.
**Scope:**
- reviewed: `FINAL_STATISTICAL_ANALYSIS.md`, `PAPER_RESULTS_DISCUSSION.md`, `ANALYSIS_X2.json`, `DESCRIPTIVE_X2.json`,
  the tables, the figures and the frozen code (`x2_analysis.py`, `v5_analysis.py`);
- not changed: frozen data, methods, thresholds and hypotheses.

This review was written and committed **before** the derived paper artifacts were revised. The revisions are listed in
§3 with their reasons.

## 1. Checklist

| # | Check | Result | How verified |
|---|---|---|---|
| 1 | All four platforms included | ✅ | `ANALYSIS_X2.json`: 4 platforms, all admissible, 0 missing cells, seed sets match the protocol |
| 2 | Primary outcome and estimand match the pre-registration | ✅ **with a scope note** (D2) | ℓ = per-seed log ratio of victim mean user TTFT (`x2_analysis.load_cell` ≡ protocol §6 ≡ `v5_analysis`). Under A2 the estimand is the shape effect for a stratified-arrival competitor (A2 review §4); the drafts did not say so |
| 3 | 1.25× threshold implemented correctly | ✅ | `v5_analysis.EQ_HI = log(1.25)`; `p_superiority` is a one-sided t of mean ℓ against EQ_HI; TOST uses [log 0.8, log 1.25]. Pinned (`pin_v5`, `pin_x2`) |
| 4 | Holm follows the frozen protocol | ✅ | F-H1 is Holm over 4 and F-H23 Holm over 8, at α 0.05 (`v5_analysis.holm`, step-down). An independent re-implementation gives the same decisions for both families |
| 5 | H1–H4 decisions match the statistics | ✅ | H1: every p > 0.9999 and no Holm rejection, so not supported 0/4. H2/H3: max p 8.5e-11 < 0.05/8, so 8/8 equivalent. H4: backend TOST p ≤ 3.8e-17 and engine queue negligible in all arms, so 4/4. Verdict: 0 replicating, NOT REPLICATED AT THIS POWER |
| 6 | Effect sizes, CIs and p-values reported correctly | ✅ | All 16 cell ratios and 95 % CIs, the 4 backend ratios and CIs, and the 12 TOST p-values in both drafts were regenerated from the JSON and string-matched: 0 mismatches |
| 7 | Descriptive vs confirmatory distinguished | ✅ | Confirmatory results come only from `ANALYSIS_X2.json`. Descriptive results (decomposition, Welch contrasts, model × GPU) carry no p-values and are labelled as such |
| 8 | X2a–X2d interpretations match the designs | ✅ **with a note** | X2a = D vs S at C = 8; X2b = A/A-ind S vs S at C = 8; X2c = D vs S direct; X2d = D vs S at C = 32. Note: X2a, X2c and X2d share seeds 23000–23009, so the Welch contrasts treat cells as independent; this is descriptive only and is now stated |
| 9 | Figures and tables match the source | ✅ | Both figures and all three tables are drawn by `x2_final_descriptive.py` from `DESCRIPTIVE_X2.json`, which is regenerated reproducibly. Figure annotations equal the table values; checked visually after the tick fix |
| 10 | Limitations and negative findings accurate | ❌ → corrected | D1–D3 below |

## 2. Discrepancies found

### D1. The "moderate load" explanation is contradicted by the frozen data (scientific)

- **What the drafts said.** `FINAL_STATISTICAL_ANALYSIS.md` §3.4 and `PAPER_RESULTS_DISCUSSION.md` (Discussion,
  "Relation to the original effect") offered as the working explanation that X2's effect (about 1.08×) is smaller than
  v5's (1.565×) because X2 "sampled a single moderate-load point".
- **What the data show.** `V5_X2_OPERATING_POINT.md` puts v5 Stage A, which carries the 1.565× H1 effect, on the same
  model and GPU as X2 g0m0 (Qwen2.5-7B, RTX 3090), at an essentially identical operating point:

  | | v5 Stage A | X2a g0m0 |
  |---|---|---|
  | Offered competitor load | 200 tok/s | 205 tok/s |
  | Slot demand ρ (X2's frozen definition), control / attack | 0.433 / 0.576 | 0.422 / 0.572 |
  | Mean gateway in-flight, control / attack | 3.44 / 4.44 | 3.34 / 4.40 |

- **Conclusion.** The load explanation is not supported for the comparison it was used for. It is removed.

### D2. Cross-protocol magnitude comparison without the arrival-law qualifier (scope)

- **The standing commitment.** The A2 review (`docs/X2_AMENDMENT_A2_REVIEW.md` §4, written before any A2 main data)
  states:
  - A2 "changes the estimand";
  - X2-A2 magnitudes are "not directly comparable" with v5;
  - cross-protocol statements "should be qualitative or stated with the arrival law".
- **What the drafts did.** They compared 1.08× with 1.565× numerically, and listed A2 only as one possible
  contributor.
- **What the measured operating-point data show.** These are descriptive measurements, not a test:
  - the competitor inter-arrival CV is 0.99 in v5 vs 0.41 in X2 (A2 stratified);
  - the fraction of the window at the cap in the attack arm is 0.107 vs 0.020;
  - the victim gateway queue in the attack arm is 57.7 vs 6.2 ms.
- **What remains untested.** Whether the arrival law causes the smaller effect: X2 has no iid-uniform main arm, and
  host, server instance and date also differ.
- **Correction.** The drafts now state the arrival-law difference as the measured difference, label any causal reading
  as untested, and qualify the cross-protocol comparison as the A2 review requires.
- **Also qualified.** The protocol's power table (v5 effect 1.565×) was computed under the iid arrival law. The
  "at this power" in the frozen verdict label refers to that table; the drafts now say so.

### D3. A2-main control slot demand not reported alongside calibration A (owed report)

- **The commitment.** The A2 review promised that A2-main control slot demand would be "reported alongside the
  calibration-A values".
- **What the drafts did.** They reported only calibration-A ρ_ctl, 0.41–0.43.
- **The measured A2-main values** (X2a control arms, same definition):

  | | g0m0 | g0m1 | g1m0 | g1m1 |
  |---|---|---|---|---|
  | Calibration A ρ_ctl | 0.408 | 0.418 | 0.423 | 0.426 |
  | A2 main, X2a control | 0.422 | 0.431 | 0.470 | 0.472 |

  G1 is about 0.05 higher under A2. The A2 review anticipated this: slot demand includes service time, which depends on
  concurrency.
- **Correction.** Now reported in both drafts.

### Minor (no scientific impact)

- **The specification record's timestamp** said "about 18:05" while the true commit was 17:58:45. It was corrected with
  a visible note; the original sentence is preserved.
- **The evidence-audit draft** had a run-count phrasing error ("272 runs per platform-arm pair set"), fixed before its
  first commit. The two audit-script bugs (`git_dirty` string parsing and the G1 checksum path base) are disclosed in
  `FINAL_EVIDENCE_AUDIT.md`.

## 3. Changes made to derived artifacts after this review (frozen artifacts untouched)

| File | Change |
|---|---|
| `FINAL_STATISTICAL_ANALYSIS.md` | §3.2 and §3.4 rewritten per D1 and D2; A2-main ρ added (D3); X2a/X2c/X2d seed sharing noted under §2.3; limitations updated |
| `PAPER_RESULTS_DISCUSSION.md` | Results: operating points report calibration-A and A2-main ρ. Discussion: "Relation to the original effect" rewritten per D1 and D2; the internal note resolved |
| — | `ANALYSIS_X2.*`, `DESCRIPTIVE_X2.json`, the tables and the figures are unchanged: their numbers were correct |
