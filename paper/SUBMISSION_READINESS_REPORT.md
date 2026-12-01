# Submission-readiness revision report, 2026-12-01

- **Baseline:** commit `c06e326` (the major revision).
- **This revision:** P0–P5 of the "Submission Readiness Revision" request.
- **Constraints kept:**
  - no experiment, GPU, AWS or inference call;
  - no change to frozen hypotheses, analysis code, thresholds, verdicts or evidence;
  - no new statistical test;
  - no new reference.

## 1. Outcome

| Item | Result |
|---|---|
| **Full-length version** (`main.tex` + `sections/` → `main.pdf`) | 14 pages; references start on p. 13. Retitled and reframed (P0, P1); otherwise the c06e326 content. The baseline is preserved at `c06e326`. |
| **Submission version** (`submission.tex` + `sections_submission/` → `submission.pdf`) | 11 pages; **main text ends on p. 10**, with references on pp. 10–11. Rendered pages show about 9.6 pages of main text. |
| **Build, both versions** | 0 errors, 0 undefined references or citations, 0 overfull boxes. Only cosmetic underfull warnings. |
| **Venue compliance** | **Not claimed.** No venue rules were provided or verified. The IEEEtran two-column format is the existing one. |
| **Fonts, margins, spacing, figure sizes** | Unchanged. No `\vspace` hacks, no font scaling, no `\resizebox` shrinking beyond the existing Fig. 1 fit-to-width. |

## 2. P0: replication framing

The full audit is in `REPLICATION_FRAMING_AUDIT.md`. Summary:
- **Title:** "Four-Platform Replication" became "Four-Platform **Evaluation**".
- **Abstract:**
  - "designed as its replication";
  - one sentence on what A2 changed (the competitor arrival law) and what it kept (counts, budgets, shapes, caps,
    victims);
  - "X2 is not an exact replication";
  - "qualitative pattern reappeared …, but its magnitude did not";
  - "the magnitude gap cannot be attributed to [the arrival law] or to any other single factor".
- **§I:**
  - "This study" now says "preregistered evaluation … designed to test whether the v5 effect replicates";
  - a new paragraph, "Not an exact replication" (full version), or a bold sentence (submission version);
  - "Results" separates the qualitative pattern from the magnitude;
  - C2 is renamed.
- **§III:** a new paragraph, "What X2 replicates, and what it does not". It gives:
  - three levels: magnitude (preregistered), qualitative pattern (partly preregistered), and evaluation under A2;
  - v5's own H1 (p = 0.030, 95% lower bound 1.236);
  - the full kept vs changed list relative to v5.
- **§IV-C:** calibration was not re-selected under A2, and main-stage ρ was measured again. Source: A2 review §4.
- **§VI-B:** the verdict concerns the magnitude prediction under X2's arrival law. It does not say that v5 was wrong
  or that the mechanism is absent.
- **§VII-A:** "the preregistered magnitude did not reappear under X2's arrival law". The failure cannot be attributed
  to the earlier estimate or to the change of law.
- **§VIII:** "may itself explain much of" became "may itself contribute to …, although X2 cannot test this".
- **§IX:** the A2 caveat, and "qualitative pattern reappeared, its magnitude did not".
- **"Partial replication":** evaluated and **not** adopted as a headline label (audit §3). It could be read as
  softening the frozen negative verdict.
- **Kept verbatim:**
  - the frozen verdict, NOT REPLICATED AT THIS POWER;
  - the verdict labels and the replication rule;
  - every H1–H4 decision.

## 3. P1: novelty

The full analysis is in `NOVELTY_GAP_ANALYSIS.md`.
- **New Table I (both versions), "Positioning against the most closely related work":** seven lines of work, each
  with an "Establishes" column and a "This paper" column. It is hand-written in `tables_hand/tab_novelty.tex` and
  uses only verified bibliography entries.
- **New §II paragraph, "The gap":** a hedged "we are not aware of" statement. Its value is the measured size,
  location and cross-platform stability of a known mechanism, not the mechanism itself.
- **Contributions renamed C1–C4:**
  - C1: measurement and localization of gateway-side interference;
  - C2: four-platform preregistered evaluation with a negative primary magnitude result;
  - C3: descriptive evidence that similar mean slot occupancy can coexist with different cap saturation and waiting;
  - C4: methodology (formerly "M").
- **Not claimed:**
  - token-aware fairness, gateway queueing, continuous batching or a scheduler;
  - that arrival timing caused the v5–X2 gap.

## 4. P2: what the submission version cuts and where each item lives

| Cut | Submission version | Retained in |
|---|---|---|
| §II per-area paragraphs (8 paragraphs, about 1.2 pages) | 3 paragraphs + Table I + "The gap". Every one of the 39 references is still cited. | full-length §II |
| §I "What is known" / "What is unresolved" / "Implications" | merged into 3 paragraphs; the implications paragraph is dropped (covered in §VII-C) | full-length §I |
| RQ1–RQ5 as separate run-in lines | one paragraph | full-length §III |
| Fig. 1(b) per-arm procedure | described in §IV-E text (15 s guard, 120 s arm, snapshots outside the window) | full-length Fig. 1(b) |
| §IV-E execution and gates (2 paragraphs) | 1 paragraph; all 14-gate categories named | full-length §IV-E |
| §V-A bullet list (driver version, launch-script detail) | 1 paragraph; the serving template is in the Table IV caption | full-length §V-A |
| Fig. 3 calibration curves | dropped; L and ρ_ctl are in Table IV and §V-B | full-length Fig. 3 |
| §V-D (A3), §V-E (A5/A6), §V-F | one §V-C paragraph "Amendments, campaign and sample sizes" | full-length §V-D–F; protocol amendment docs |
| Table VIII model × GPU | dropped; the span 0.0045 and quotients 0.998–1.004 are stated in §VI-E | full-length Table VIII |
| Figure captions (Figs. 1, 2, 4, 5) | shortened | full-length |
| §VII-A enumerated list; §VII-C bullets; "Measuring small effects" | condensed into prose; the measuring paragraph is dropped (covered by C4 and §II) | full-length §VII |
| §VIII threats (9 paragraphs) | 8 shorter paragraphs; "External validity" folded into "Operating point" and "Gateway implementation" | full-length §VIII |
| §IX (2 paragraphs) | 1 paragraph | full-length §IX |
| Artifact availability, AI statement | shortened; both still present | full-length |

**Preserved in the submission version** (P3 check, by `grep` and by reading the rendered pages):
- the abstract, which is identical to the full version;
- Tables II (hypotheses), III (cells), V (confirmatory), VI (16 cells), VII (decomposition) and VIII (v5 vs X2);
- the forest and decomposition figures, and the timeline figure;
- every H1–H4 decision;
- both equivalence margins and the TOST, Holm and one-sided procedures;
- the A/A resolvability rule and the design power;
- the threats on GPU confounding, the missing interaction test, the wide margin, the approximate Welch intervals,
  the single operating point, synthetic traffic and blinding;
- the v5 vs X2 estimand difference.

## 5. P3: statistical and scientific consistency (both versions)

| Required conclusion | Full | Submission |
|---|---|---|
| H1 unsupported on 4/4 | yes (Abstract, §I, §VI-B, Table V, §VII-A, §IX) | yes (same places) |
| H2–H4 hold on 4/4 | yes | yes |
| Verdict NOT REPLICATED AT THIS POWER | 5 occurrences | 4 occurrences |
| X2a ratios 1.075–1.079 | yes | yes |
| H2/H3 margin [0.8, 1.25]; H4 margin [0.9, 1.1] | yes | yes |
| Gateway queue 83–93% | yes | yes |
| v5 vs X2 arrival-timing explanation stays observational ("untested", "cannot be attributed") | yes | yes |
| GPU confounded with host, network and runner | yes | yes |
| No preregistered model × GPU interaction test | yes | yes |
| Nominal (calibration-selected) vs realized (scheduled) load | §IV-B, §V-C, Tables IV and IX | §IV-B, §V-B, Tables IV and VIII |
| Full-precision JSON sourcing of generated tables | unchanged `make_assets.py` (asserts equality with `ANALYSIS_X2.json`) | same generated tables |

**Number check.** Every decimal or multi-digit number in both versions was compared with the text validated at
`c06e326`. The only new number is v5's H1 p = 0.030. Its source is `docs/RESULTS_V4_V5.md` line 92 (p = 0.0298);
its lower bound 1.236 matches `V5_X2_OPERATING_POINT.json` (1.23617).

**Citations.** All 39 `references.bib` entries are cited in **both** versions. No entry was added or changed in this
revision; all were verified in the earlier revisions (sources noted in the bib file).

## 6. Writing-only fixes applied from the three-reviewer assessment

- "simple, widely deployed/used policy" is now "one simple admission policy", which removes an uncited claim.
- §IV-C adds that the frozen rate selection was not repeated under A2 and that main-stage slot demand was measured
  again.

## 7. P5: validation

| Check | Result |
|---|---|
| Build `main.tex` / `submission.tex` | 14 / 11 pages; 0 errors; 0 undefined references or citations; 0 overfull boxes |
| Visual inspection | All 14 + 11 rendered pages inspected at 70 dpi after the framing and length edits. No overlapping text, no clipped figures, no "??". An earlier render showed a malformed cross-reference "§III-0c" (a `\label` on a run-in paragraph); it is fixed by referencing §III, and a text scan of both PDFs confirms that no `§…-0` or `??` remains. |
| Cosmetic, not fixed | Full-length p. 7: about two lines of vertical stretch under the §V-C heading, from IEEEtran's flush-bottom page balancing around a float. The submission version does not have it. |
| Numbers | §5 above |
| Citations | §5 above |
| Claim matrix | `CLAIM_EVIDENCE_MATRIX.md`: renumbered for the full version; a numbering map for the submission version; C4; new rows F1–F5, N1 and N2 |
| pytest | 770 passed, 1 skipped (the opt-in real-GPU test), 245 s; full repository suite |
| ruff (`src tests scripts paper/scripts`), mypy (`src/quotashift` + the new verifier) | clean |
| Pins | `pin_v5`, `pin_x2`, `pin_x2_a2` … `pin_x2_a6` `--check`: all 7 match |
| Provenance | `PROVENANCE_SHA256_FINAL.json`: 4,465/4,465 match. `PROVENANCE_SHA256_CLOSEOUT.json`: 4,461/4,465. The 4 mismatches are the same pre-existing closeout documents that `a0d98c6` edited after that manifest was written (documented in `REVISION_REPORT.md`); this revision does not touch them. |
| Frozen evidence | `git diff c06e326` outside `paper/`: only `docs/DECISIONS.md` and `IMPLEMENTATION_STATUS.md` (a log entry). No file under `reports/`, `experiments/`, `results/`, `src/` or `scripts/` changed. |
| New tooling | `paper/scripts/verify_provenance.py`: a read-only manifest verifier used for the check above, documented in README "Reproducibility check" |

## 8. Remaining scientific weaknesses

These are not fixable by writing; details are in `THREE_REVIEWER_ASSESSMENT.md`.
1. **One operating point per platform** (ρ_ctl ≈ 0.43; cap reached 2–5% of the time). There is no load dose-response
   or near-saturation data. [new experiment]
2. **A2 confounds the magnitude comparison with v5.** There is no i.i.d.-arrival arm, so the 1.565 → 1.08 gap is
   unattributed. [new experiment]
3. **Textbook mechanism.** Novelty rests on measurement (C1, C2, C4); C3, the most novel finding, is descriptive.
   [a new experiment would make C3 confirmatory]
4. **The H2/H3 margin is wide relative to the effect.** "Specific to the binding cap" rests on descriptive contrasts.
   [a new preregistration]
5. **GPU is confounded with platform; the workload is synthetic; there are two 7B models and one engine version.**
   [new experiments]
6. **Unpublished v5 comparator.** [release it with the artifact]

**Tentative assessment:**
- borderline for a main-track MLSys or empirical-systems venue;
- a strong candidate for a measurement, reproducibility or negative-results track, or a workshop.

## 9. Owner decisions before submission

1. Choose the venue and verify its official call:
   - template, page limit and whether references are excluded;
   - appendix and supplementary policy;
   - anonymization rules;
   - AI-use statement.
2. Port to the venue template if it is not IEEEtran (MLSys, for example, uses its own), and re-check the length.
3. Decide whether to upload the full-length version as anonymized supplementary material. The submission text
   refers to an "extended version".
4. Release the artifact: the anonymized repository subset, the v5 protocol and derived data, and an archive DOI.
5. Authors, affiliations and acknowledgments (camera-ready).
