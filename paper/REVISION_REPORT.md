# Revision report: QuotaShift X2 manuscript, major revision (2026-12-01)

**Scope.** This was a presentation and accuracy revision of `paper/`, done from the frozen X2 record.
- **Not run:** no new experiments, no model inference, no GPU or AWS action.
- **Not changed:** the frozen data, analysis code, statistical methods, hypotheses, decisions and verdict.
- **Changed:** only manuscript text, the bibliography, and the derived presentation artifacts under `paper/`
  (the generator, the figures and the tables).

**Scientific claims.** No preregistered result changed. H1 is still unsupported on 0 of 4 platforms; H2–H4 still hold
on 4 of 4; the verdict is still NOT REPLICATED AT THIS POWER. Several statements were **narrowed** so they no longer
overstate the evidence (rows 4, 5, 9, 10 and 15 below). None was broadened.

## 1. Ranked revision plan (from the Phase 1 audit) and its execution

Ranked by scientific importance. All items were executed.

| Rank | Weakness found in the audit | Kind |
|---|---|---|
| 1 | Printed CI bounds disagreed between tables because 4-decimal CSV values were re-rounded | Numerical inconsistency |
| 2 | "Equivalent to zero" / "vanished" / "removed the effect" wording for H2/H3 | Statistical language |
| 3 | The H2/H3 margin [0.8, 1.25] also classifies X2a as equivalent; this was not disclosed | Missing caveat |
| 4 | The contributions were not organized around defensible findings; the v5 gap was framed as "why smaller" | Framing |
| 5 | "544 paired runs" was ambiguous | Ambiguous statistic |
| 6 | 215 vs 216 and 10 vs 11 tok/s across Tables III and VIII were unexplained | Unresolved-looking inconsistency |
| 7 | Load, slot demand, TTFT, time at cap: definitions were scattered or implicit | Missing methodological detail |
| 8 | Related work was thin on admission control, length-aware scheduling, queueing and measurement | Positioning |
| 9 | Practical implications mixed measured findings with untested recommendations | Overreach risk |
| 10 | Page 2: the RQ labels overlapped their text; Table IV was three misaligned tabulars; figure label collisions | Formatting defects |
| 11 | Red TODO placeholders for authors, artifact and acknowledgments | Presentation |

## 2. Revisions

Each row gives the original weakness, the exact revision, the supporting evidence, the remaining limitation, and
whether a scientific claim changed.

| # | Original weakness | Exact revision | Evidence | Remaining limitation | Claim changed? |
|---|---|---|---|---|---|
| 1 | Table V printed g0m0 X2a as [1.038, **1.117**] and Table VIII the same; Table IV and the text said **1.118**. Table V printed g0m0 H2 as [**0.998**, 1.016] against Table IV's 0.997. The cause was the generator reading 4-decimal CSVs (1.1175, 0.9975) and rounding again | `make_assets.py` now reads full precision from `DESCRIPTIVE_X2.json` and `V5_X2_OPERATING_POINT.json`, and asserts that ratios, CIs and n are **exactly** equal to `ANALYSIS_X2.json`. All tables and Fig. 4 regenerated | `AN` g0m0 H1 ci95 upper = 1.117542 → 1.118; H2 lower = 0.997473 → 0.997 | None | No (presentation only) |
| 2 | Bounds that round to 1.000 hid whether an interval includes 1: g0m1 X2b lower 0.99957; g0m0 H4 backend lower 0.99970 | Such bounds now print with 4 decimals (0.9996, 0.9997), stated in the Table IV caption | `DESC` | None | No |
| 3 | The v5 victim queue was 57.7 ms in the text but 57.6 in Table VIII (CSV 57.65, rounded again) | Table VIII now comes from full precision: 57.651 → 57.7 | `OPJ` | The frozen `V5_X2_OPERATING_POINT.md` prints g1m1's attack victim queue as 42.2 (double-rounded); full precision is 42.146 → 42.1, used in the paper. The frozen file was **not** edited | No |
| 4 | Abstract: "544 paired runs" | "544 arm runs forming 272 attack/control seed pairs" (Abstract); §V-F derives 24 + 24 + 10 + 10 = 68 pairs per platform; §VI-A | `AUD` rows: 4 × (48 + 48 + 20 + 20) = 544 | None | No (clarified) |
| 5 | g0m1 load: 215 tok/s (Table III) vs 216 (Table VIII). L4: 10 (Table III) vs 11 (Table VIII) | **Resolved from source.** Table III shows the calibration-selected *nominal* L. Table VIII showed the *realized* authorized rate rounded to an integer. Requests are integers: N_D = round(LT/320) and N_S = round(320 N_D/128), so 215 → 81 × 320 / 120 = 216.0 (attack) and 202 × 128 / 120 = 215.5 (control); 10 → 4 × 320 / 120 = 10.67. Table VIII now shows both nominal L and realized control/attack to one decimal; §IV-B defines both; §V-C states the realized values | `RATES.low`; `OPJ offered_tok_s`; `scripts/build_v5.py:count`; `scenario.py:_token_matched_fixed_control` | None | No |
| 6 | Statistical language. "Equivalent to zero", "the effect disappeared/vanished", "removed the effect" (§I, §VI, §VII, §IX) | Replaced throughout with "within the equivalence margin [0.8, 1.25]", "equivalent within [0.9, 1.1]", "not resolved". Added a Results sentence: equivalence bounds the effect inside the margin and does not show it is exactly zero | Phase 5 rules; `AN` | None | **Narrowed** |
| 7 | Undisclosed: the frozen per-cell classification labels X2a itself "equivalent" under the same [0.8, 1.25] margin. So H2/H3 cannot show the direct/C = 32 effect is *smaller* than X2a | Disclosed in §VI-B and §VIII "Statistical power". "Smaller than at C = 8" now rests explicitly on the observed ratios and the descriptive ratio-of-ratio contrasts | `AN` `primary.classification` = equivalent ×16 | The contrasts are descriptive, share seeds, and are not Holm-protected | **Narrowed** |
| 8 | Contributions not organized around defensible findings | §I rewritten: problem → why it matters → what is known (explicitly not claimed as new) → what is unresolved → this study → results (negative H1 stated first) → **C1** gateway-local interference, **C2** negative preregistered replication, **C3** limits of average occupancy, **M** method → implications | — | — | No (reorganized; C3 is phrased as a measured discrepancy) |
| 9 | §VII-B, "Why the effect was smaller", read as an explanation | Retitled "Average occupancy did not predict interference (C3)". It reports the measured discrepancy: ×5.4 in time at cap and ×9.3 in victim queue at loads and mean occupancy within 3.5%. It adds the queueing-theory context [Kingman; Harchol-Balter] and v5's own Spearman 0.916 check. Arrival timing is labelled "plausible but untested". The sentence about a withdrawn earlier draft was removed | `OPJ`; V5 §3 H5 | X2 has no iid-arrival arm; other confounds are listed | **Narrowed** (no causal reading) |
| 10 | Implications mixed measurement with advice | §VII-C split into **Measured** (i–iv, each with numbers) and **Recommendations (not evaluated here)**. The 3.9× hold ratio is scoped to the seed of Fig. 2 | `DESC`, `OPJ`, `RAW23000` | Recommendations untested as interventions | No |
| 11 | Undefined or ambiguous load, slot demand and TTFT terms | New §IV-B "Definitions": user and backend TTFT, gateway queue wait (with the identity user = backend + queue), slot hold, nominal vs realized load, ρ (now numbered Eq. 1, "slot-seconds per available slot-second", no longer equated to mean in-flight/8), mean in flight, time at cap. Symbols unified to t_off and t_term in text, Fig. 1 and the Fig. 5 legend | protocol X2; `x2_select_rates.control_slot_demand` | — | No |
| 12 | Related work thin | §II restructured into the seven requested areas, each with an explicit contrast to X2. **10 new references**, all verified on 2026-12-01: Zheng et al. NeurIPS'23, S³ NeurIPS'23 (Crossref); AlpaServe OSDI'23, Clipper NSDI'17, INFaaS ATC'21, Maricq OSDI'18 (usenix.org metadata); Demers–Keshav–Shenker SIGCOMM'89, Little 1961, Kingman 1961, Harchol-Balter 2013 (Crossref) | `references.bib` verification comments | DBLP was not used (bot check). The Nexus entry was rejected because Crossref's title is truncated | No |
| 13 | Page 2: RQ1–RQ5 labels overprinted their text (IEEEtran `description`) | Replaced with bold run-in paragraphs; rendered page 3 inspected | Rendered PDF | — | No |
| 14 | Table IV was three stacked tabulars with misaligned columns; Table I was cramped | Table IV is one 6-column tabular with family header rows; Table I uses `tabularx`; table captions shortened and source paths moved to README and this matrix | Rendered pages 3 and 8 | — | No |
| 15 | §VI-B had a sentence describing an all-X2a-intervals-above-1 observation without its multiplicity caveat in C1 | C1 in §I is labelled "descriptively"; §VII-A labels each statement confirmatory or descriptive | — | — | **Narrowed** |
| 16 | Figures: the Fig. 4 panel titles collided with the reference line and the threshold label was clipped; the Fig. 5 legend used raw variable names; the Fig. 3 target label collided with the curves; the Fig. 2 caption asserted "about four times longer" holds without a shown value | Fig. 4: titles on white boxes, hypothesis labels added, threshold label inside the axes. Fig. 5: math-typeset legend and arm labels. Fig. 3: label moved. Fig. 2: the generator now prints each arm's competitor count and mean slot hold (1.34 s vs 5.20 s) in the panel titles | `RAW23000` (read-only) | Fig. 2 is one illustrative seed | No |
| 17 | Red TODO placeholders | Author block anonymized for double-blind review; Artifact availability rewritten without TODO; a short "Use of AI assistance" statement replaces the acknowledgment TODO; the `\todo` macro was removed | `docs/AI_ASSISTANCE_LOG.md` | Real authors, affiliations, acknowledgments and any archive DOI are owner decisions | No |
| 18 | Intro said the v5 effect "disappeared" at C = 32 and direct | Now states the v5 values: C = 32 ratio 0.993 (equivalent), direct 0.997 | V5 §3.2 and §3 text | — | **Narrowed** |
| 19 | mypy error in `make_assets.py` (`sorted(key=ps.get)`) | `key=lambda k: ps[k]` | `mypy` clean | — | No |

## 3. Items checked and found consistent (no change needed)

| Check | Result |
|---|---|
| The 14 validity gates, 16 cells | `AUD`: `gates` = 14 and `gates_failed_any_severity` = [] for all 16 cells |
| H1 p-values > 0.9999; Holm F-H1 rejects none; F-H23 rejects all 8 | `AN` `families`; Holm-adjusted values recomputed by step-down and matching the frozen decisions |
| H2 p_TOST ≤ 8.5e-11; H3 ≤ 5.8e-11; H4 ≤ 3.8e-17 | `AN` |
| Decomposition: user = backend + queue in each arm; 83–93% (83.05–93.05%) | `DESC` `means_ms`; generator assertion `Δuser = attack − control` |
| X2a spread 0.0045; quotients 0.998–1.004 | `DESC` `x2a_spread` (0.004474), asserted in the generator |
| v5 vs X2 time at cap (10.7% vs 2.0%) and mean occupancy | `OPJ` |
| Prose decimals | Automated scan of every decimal in `sections/*.tex` and `main.tex` against `AN`, `DESC`, `OPJ`, `RATES`, `QUAL` and `VERDICT_POWER`. Unmatched values: v5 record values (0.993, 0.916, cited to V5), TikZ coordinates, the 0.9999 p bound, and negative SLO differences (sign only) |

## 4. Unresolved items

- **None among the numerical inconsistencies:** every one was resolved from the frozen source.
- **One frozen-file rounding artifact** remains: `reports/x2/final/V5_X2_OPERATING_POINT.md` prints 42.2 where full
  precision gives 42.1. It is documented here and not edited, because the file is part of the frozen closeout record.

## 5. Validation of this revision

- **Build:** `tectonic main.tex` gives 13 pages. No errors, no undefined references or citations, no overfull boxes.
  Underfull warnings remain, all cosmetic.
- **Visual inspection:** all 13 rendered pages were inspected at 80 dpi, and Figs. 3–5 were also inspected at
  170–200 dpi.
- **Citations:** 39 bib entries, 39 cited, 0 missing.
- **Repository checks:** pytest, ruff and mypy were run; results are in the final progress report.
- **Frozen artifacts:** `git status` shows changes only under `paper/`, `docs/DECISIONS.md` and
  `IMPLEMENTATION_STATUS.md`. No file under `reports/`, `experiments/`, `results/`, `scripts/` or `src/` changed.
- CLOSEOUT manifest note: `PROVENANCE_SHA256_CLOSEOUT.json` (fbfe7c7) no longer matches 4 closeout documents that were updated afterward in a0d98c6 (D1 execution): `scripts/evidence_backup.py`, `reports/x2/final/FINAL_CLOSEOUT.md`, `reports/backup/EVIDENCE_BACKUP_20261130.md`, `docs/X2_AWS_CLOSEOUT_COST_AUDIT.md`. This predates the revision; `PROVENANCE_SHA256_FINAL.json` verifies all 4,465 entries, and all six protocol pins verify.
