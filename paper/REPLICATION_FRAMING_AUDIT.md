# Replication framing audit (P0), 2026-12-01

**Scope:** every use of "replication", "replicated", "replicates", "failed replication" and "preregistered
replication" in the manuscript, at baseline commit `c06e326` and after this revision. Both versions are covered: the
full-length `main.tex` + `sections/`, and the submission version `submission.tex` + `sections_submission/`.

**Not changed:** the frozen verdict, the hypothesis decisions, the verdict labels and the replication rule. These are
protocol names and are used verbatim.

## 1. What A2 changed and what stayed fixed

Sources: `docs/PROTOCOL_X2_AMENDMENT_A2.md`, `docs/X2_AMENDMENT_A2_REVIEW.md` §2–§4, and
`reports/x2/final/V5_X2_OPERATING_POINT.{json,md}`.

**What A2 changed.** The competitor arrival times in fixed-count phases of the main stage:
- Before A2: N i.i.d. Uniform[0, T) arrivals, stream 101.
- Under A2: one Uniform draw per stratum of width T/N, stream 103.
- Calibration A was not changed and still used i.i.d. arrivals.

**What A2 kept identical to the pre-A2 frozen X2 files** (A2 review §2: 136/136 seed-arms each):
- competitor count;
- authorized tokens;
- request ids, prompts and shapes;
- victims (ids, times, prompts, shapes);
- caps, seeds and the analysis.

**Estimand (A2 review §4, written before any A2 data existed).**
- X2-A2 estimates the shape effect for a competitor whose requests are spread one per stratum.
- Its magnitudes are "not directly comparable" with v5, X1 or calibration A.

The relevant comparison is with v5's H1 cell, which also differs from X2 in other ways. Sources:
`docs/PROTOCOL_V5.md` §2 and the protocol X2 draft (whose §2 lists what X2 added).

| Aspect | v5 H1 cell | X2 |
|---|---|---|
| Gateway (global FCFS, C = 8 / 32, direct path) | yes | same |
| Victims (3 × Poisson 0.3 rps, 64 output tokens, SLO 2 s / 30 s) | yes | same |
| Shapes D 64/256 vs token-matched S 64/64 | yes | same |
| Endpoint (geometric-mean ratio of victim mean user TTFT) | yes | same |
| Decision rules (H1 one-sided t vs log 1.25, TOST, Holm) | frozen v5 | imported unchanged |
| vLLM version | 0.17.1 | 0.17.1 |
| Model / GPU | Qwen2.5-7B / RTX 3090 | g0m0 same; plus 3 other platforms |
| **Competitor arrival law** | i.i.d. uniform (gap CV 0.99) | **stratified, A2 (gap CV 0.41)** |
| Load selection | L = 200 fixed | per-platform calibration (g0m0: L = 205) |
| Seeds | 10 (5000–5009) | 24 / 10 (23000–23023) |
| Instrumentation and qualification | v5 procedure | X2 boundary snapshots, Q0/Q1 qualification |
| Date and server instance | earlier | different |

**v5's own H1 result.** It was supported at p = 0.030, with a 95% lower bound of 1.236, just below the 1.25 threshold
(`docs/RESULTS_V4_V5.md` line 92). It was a 10-seed estimate close to the threshold. The revision now states this,
so readers do not treat 1.565 as a precise target.

## 2. Three levels, kept distinct

| Level | Preregistered? | X2 result | Wording now used |
|---|---|---|---|
| **Magnitude:** R > 1.25 at C = 8, motivated by 1.565 | yes (H1 + verdict) | not supported on 0/4 platforms; verdict NOT REPLICATED AT THIS POWER | "the preregistered magnitude did not reappear under X2's arrival law" |
| **Qualitative pattern:** binding-cap-dependent and admission-local | partly. H2–H4 test "not in the engine, not without a binding cap"; R > 1 at C = 8 is descriptive | reappeared on 4/4 platforms, partly descriptively | "v5's qualitative pattern reappeared (descriptively)" |
| **Cross-platform evaluation under A2** | yes (all X2 tests are under A2) | as in Tables IV–VII | "every X2 estimate refers to X2's own workload, including its stratified arrivals" |

## 3. Is "preregistered cross-platform evaluation and partial replication" more accurate?

**Decision:** we adopted "preregistered four-platform evaluation" for the title and framing. We did **not** use
"partial replication" as a headline label.

**Reasons:**
- **"Replication" in the title overclaims.** The previous title said "Four-Platform Replication". Because of A2, X2
  is not an exact (direct) replication of any v5 cell, so the word overstates the correspondence.
- **"Partial replication" invites a softer reading of the verdict.**
  - The only preregistered replication criterion is the conjunction H1 ∧ H2 ∧ H3 ∧ H4.
  - It failed on every platform.
  - The parts that "replicated" (the qualitative pattern) are partly descriptive: R > 1 at C = 8 was not
    preregistered.
  - Calling the result a "partial replication" could be read as weakening the negative H1 result, which the
    restrictions forbid.
- **The accurate wording is precise and used in §III-C:**
  - "a conceptual, not exact, replication of the magnitude, and a cross-platform evaluation of the qualitative
    pattern";
  - "designed as its replication" in the abstract.

## 4. Occurrence audit

**Baseline:** `c06e326`. **Current:** full-length and submission versions.

| # | Location (baseline) | Baseline wording | Problem | Current wording |
|---|---|---|---|---|
| 1 | Title | "A Preregistered Four-Platform Replication of …" | implies an exact replication | "A Preregistered Four-Platform Evaluation of …" |
| 2 | Abstract | "We report its preregistered replication on four … platforms" | the same; A2 not mentioned | "a preregistered evaluation, designed as its replication …"; a new sentence on what A2 changed and kept; "X2 is not an exact replication"; the closing sentence says the gap cannot be attributed to A2 or any single factor |
| 3 | Abstract | verdict NOT REPLICATED AT THIS POWER | none (frozen label) | unchanged |
| 4 | Keywords | "replication" | acceptable; the study tests a replication rule | unchanged |
| 5 | §I "This study" | "X2 is the preregistered replication on a full 2×2" | exact-replication implication | "a preregistered evaluation … designed to test whether the v5 effect replicates" |
| 6 | §I (new) | — | A2's role was mentioned only in §IV-C and §VII-B | new paragraph "Not an exact replication" (full); a bold sentence in "This study" (submission) |
| 7 | §I "Results" | — | no qualitative vs magnitude distinction | "v5's qualitative pattern reappeared …; its magnitude did not, and the change of arrival law prevents attributing the gap" |
| 8 | §I C2 | "A preregistered cross-platform replication with a negative primary result" | the same | "A four-platform preregistered evaluation with a negative primary magnitude result" |
| 9 | §III replication rule | "A platform replicates iff …" | none (frozen rule) | unchanged |
| 10 | §III (new §III-C) | — | did not say what X2 replicates | new paragraph: the three levels, v5's own H1 (p = 0.030, lower bound 1.236), and kept vs changed relative to v5 |
| 11 | §III design power | P(REPLICATES) | frozen label | unchanged |
| 12 | §VI-B | "no platform met the replication conjunction, and the frozen verdict is …" | correct, but open to over-reading | added: "The verdict concerns the magnitude prediction, evaluated under X2's arrival law; it does not say that v5's estimate was wrong, and it does not say that the mechanism is absent." |
| 13 | §VII-A item 1 | "The preregistered large effect did not replicate" | does not mention A2 | "The preregistered magnitude did not reappear under X2's arrival law" |
| 14 | §VII-A closing | "What failed was the preregistered magnitude." | — | added: the failure cannot be attributed either to the earlier estimate or to the change of law |
| 15 | §VII-C | "it is not part of this replication" | the word "replication" for X2 | "it is not part of X2" |
| 16 | §VIII arrival law | "the A2 choice may itself explain much of the smaller effect" | leans causal | "may itself contribute to the smaller effect, although X2 cannot test this" |
| 17 | §IX | "tested a preregistered prediction … on four … platforms" | no A2 caveat | "motivated by an earlier single-platform study …; X2 changed the competitor arrival law … and is not an exact replication"; ends with "qualitative pattern reappeared, its magnitude did not" |
| 18 | README, report titles | old title | — | updated |

## 5. Consistency check after revision

`grep -i replicat` over both versions finds only these uses:
- (a) frozen labels (`replicates`, `REPLICATES-ON-k`, `NOT REPLICATED AT THIS POWER`, "replication rule",
  "replication conjunction");
- (b) "designed as its replication" or "designed to test whether the v5 effect replicates";
- (c) "not an exact replication" or "conceptual, not exact, replication";
- (d) the keyword.

No sentence calls X2 an exact, direct or failed replication of v5. No sentence attributes the 1.565 vs 1.08 gap to
the arrival law.
