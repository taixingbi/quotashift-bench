# QuotaShift X2 manuscript

**Equal Tokens, Unequal Waits? A Preregistered Four-Platform Evaluation of Output-Length Interference at a Shared LLM
Serving Gateway**

- **Format:** IEEE conference (`IEEEtran`), two columns. No venue has been chosen, and compliance with any specific
  venue's rules is **not** claimed. See "Target venue" below.
- **Anonymity:** the author block is anonymized for double-blind review.
- **History:** this manuscript has gone through three versions, all written from the frozen X2 record. No experiment,
  inference call or change to frozen artifacts was made for any of them.

| Date | Version | Commit | Records |
|---|---|---|---|
| 2026-11-30 | First complete draft | `d880901` | — |
| 2026-12-01 | Major revision | `c06e326` | `REVISION_REPORT.md`, `REVIEWER_SELF_ASSESSMENT.md` |
| 2026-12-01 | Submission-readiness revision (this one) | — | `SUBMISSION_READINESS_REPORT.md` |

## Two versions

| Version | Source | PDF | Length | Purpose |
|---|---|---|---|---|
| **Full-length** | `main.tex` + `sections/` | `main.pdf` | 14 pages; references start on p. 13 | Extended version with all operational detail; the record for the claim matrix |
| **Submission** | `submission.tex` + `sections_submission/` | `submission.pdf` | 11 pages; main text ends on p. 10, references on pp. 10–11 | Target: ≤ 10 pages of main text, references excluded |

**What both versions share:**
- the abstract, hypotheses, decisions and every headline number;
- `tables/` (generated), `tables_hand/tab_novelty.tex`, `figures/` and `references.bib`.

**What the submission version omits.** The full-length version keeps all of these:
- Fig. 1(b), the calibration figure and the model × GPU table, whose values are stated in the text;
- the long per-area related-work paragraphs, replaced by Table I and three paragraphs;
- operational detail of amendments A3–A6.

**Not used to reach the length:** fonts, margins, line spacing or figure sizes were not reduced. The baseline
full-length manuscript before this revision is preserved at commit `c06e326`.

## Layout

```text
paper/
├── main.tex, sections/                 # full-length version
├── submission.tex, sections_submission/# submission-length version (same preamble, abstract, tables, figures, bib)
├── main.pdf, submission.pdf            # compiled (committed deliverables)
├── references.bib                      # 39 verified entries (see "References")
├── figures/                            # generated vector PDFs + SOURCES.json (input SHA-256)
├── tables/                             # generated LaTeX tables (do not edit by hand)
├── tables_hand/tab_novelty.tex         # hand-written positioning table (literature, no data)
├── scripts/make_assets.py              # regenerates every data-bearing figure and table
├── CLAIM_EVIDENCE_MATRIX.md            # every claim -> section (both versions), source, value, status
├── REPLICATION_FRAMING_AUDIT.md        # P0: every "replication" use; A2 kept/changed; framing decision
├── NOVELTY_GAP_ANALYSIS.md             # P1: what is established, the gap, C1-C4, novelty risk
├── THREE_REVIEWER_ASSESSMENT.md        # P4: three simulated skeptical reviews
├── SUBMISSION_READINESS_REPORT.md      # this revision: changes, cuts, validation, remaining weaknesses
├── REVISION_REPORT.md, REVIEWER_SELF_ASSESSMENT.md   # previous (major) revision, kept as history
└── README.md
```

## Build

From the repository root:

```sh
uv sync
uv run python paper/scripts/make_assets.py     # figures/*.pdf, tables/*.tex, figures/SOURCES.json
cd paper
tectonic main.tex                              # full-length   -> main.pdf
tectonic submission.tex                        # submission    -> submission.pdf
# or, with TeX Live:  latexmk -pdf main.tex && latexmk -pdf submission.tex
```

- **Tested toolchain:** Tectonic (XeTeX engine), which fetches the required TeX packages on first use.
- **Fonts:** under XeTeX the text font is TeX Gyre Termes, a Times clone; under pdfLaTeX it is IEEEtran's Times.
- **Clean build state, both versions:** no LaTeX errors, no undefined references or citations, no overfull boxes.
  Only cosmetic underfull-box warnings remain.
- **Checking the length:** `pdftotext -layout submission.pdf - | grep -n REFERENCES` gives the page where the
  references start. Main text is everything before that heading, including the artifact and AI-assistance notes.

## Reproducibility check

From the repository root. None of these steps uses the network, a GPU or AWS.

```sh
for s in pin_v5 pin_x2 pin_x2_a2 pin_x2_a3 pin_x2_a4 pin_x2_a5 pin_x2_a6; do uv run python scripts/$s.py --check; done
uv run python paper/scripts/verify_provenance.py reports/x2/final/PROVENANCE_SHA256_FINAL.json   # 4,465 files
uv run pytest -q && uv run ruff check src tests scripts paper/scripts && uv run mypy src/quotashift
```

`make_assets.py` reads only frozen outputs, at full precision: `ANALYSIS_X2.json`, `DESCRIPTIVE_X2.json` and
`V5_X2_OPERATING_POINT.json`, not the 4-decimal CSV views. Every printed value is therefore rounded once. The script
asserts that the descriptive cell ratios, CIs and n are exactly equal to the frozen confirmatory output, and it
records the SHA-256 of every input in `figures/SOURCES.json`. The timeline figure needs
the git-ignored raw records of one seed, which are present locally and in the verified off-machine backup. Without
them the script skips that figure and says so.

## Figure and table provenance

Numbering below is for the full-length `main.pdf`. The submission version's numbering is mapped in
`CLAIM_EVIDENCE_MATRIX.md`.

| Item | Content | Source data | Generated by |
|---|---|---|---|
| Fig. 1 | System, measurement points, per-arm procedure (schematic) | protocol X2 §4; `docs/X2_INSTRUMENTATION_SPEC.md` | TikZ in `sections/04_methodology.tex` |
| Fig. 2 `fig_timeline_seed23000.pdf` | Arrivals and gateway occupancy, seed 23000, g0m0 X2a, both arms; panel titles give the competitor count and mean slot hold | `results/x2_g0m0_X2a_decode_vs_short_low_C8__{control,attack}/*_fcfs_23000/requests.parquet` (private) | `make_assets.py` `fig_timeline` |
| Fig. 3 `fig_calibration.pdf` | Calibration A: ρ_ctl vs load, with the selected low point | `experiments/x2/<p>/RATES.json` | `fig_calibration` |
| Fig. 4 `fig_effects_forest.pdf` | All 16 cell ratios with 95% CI | `reports/x2/final/DESCRIPTIVE_X2.json` (= `ANALYSIS_X2.json`, asserted) | `fig_effects` |
| Fig. 5 `fig_x2a_decomposition.pdf` | X2a TTFT split: backend vs gateway queue | `DESCRIPTIVE_X2.json` `means_ms` | `fig_decomposition` |
| Table I, II | Hypotheses; cell design | protocol X2 §6; scenario YAMLs | hand-written in `sections/03`, `04` (design, not data) |
| Table III `tab_platforms.tex` | Platforms, KV, hold, low, ρ_ctl, wall time | `experiments/x2/<p>/{QUALIFICATION,RATES}.json`, `FINAL_EVIDENCE_AUDIT.json` | `tab_platforms` |
| Table IV `tab_confirmatory.tex` | H1–H4 with p, Holm-adjusted p, decisions | `reports/x2/ANALYSIS_X2.json` (+ backend CIs from `DESCRIPTIVE_X2.json`) | `tab_confirmatory` |
| Table V `tab_cells.tex` | 16 cells | `DESCRIPTIVE_X2.json` | `tab_cells` |
| Table VI `tab_mechanism.tex` | Decomposition; C8/C32 and C8/direct contrasts | `DESCRIPTIVE_X2.json` (`means_ms`, `contrasts`) | `tab_mechanism` |
| Table VII `tab_heterogeneity.tex` | Model × GPU ratios | `DESCRIPTIVE_X2.json` | `tab_heterogeneity` |
| Table VIII `tab_operating_point.tex` | v5 vs X2 operating points; nominal L and realized load | `V5_X2_OPERATING_POINT.json`, `RATES.json` | `tab_operating_point` |

**How the Holm-adjusted p-values are computed.** The Holm-adjusted p-values in Table IV are the standard
step-down transform of the frozen unadjusted p-values. They reproduce the frozen accept/reject decisions; the
decisions themselves are copied from `ANALYSIS_X2.json`.

## References

All 39 entries are cited in the text. Every entry was checked against a source of record: 29 on 2026-11-30, and the
10 added in the major revision on 2026-12-01. The source is noted above each entry in `references.bib`.
- **USENIX papers** (Orca, Sarathi-Serve, DistServe, VTC fairness, Llumnix, Clockwork): checked against the
  `citation_*` metadata on the usenix.org presentation pages, which gives the title, authors, proceedings, pages
  and ISBN.
- **DOI-bearing papers:** checked against Crossref (`api.crossref.org/works/<doi>`) or OpenAlex. Pages and volumes
  are as the registry reports them.
- **arXiv preprints:** checked against OpenAlex records, with the arXiv DOI.

No entry is a placeholder. DBLP refused automated queries, so it was not used. A candidate (Nexus, SOSP'19) was
dropped because its registered Crossref title is truncated.

## Scientific summary (for authors and reviewers)

| Hypothesis | Result | Status |
|---|---|---|
| **H1** (primary): decode-heavy vs short at gateway C = 8, ratio > 1.25 | Not supported on 0/4 platforms; ratios 1.075–1.079, 95% CIs [1.033–1.038, 1.112–1.124] exclude 1.25; p > 0.9999 | **Unsupported** (precise, not underpowered) |
| **H2**: direct vLLM, equivalent within [0.8, 1.25] | 4/4; ratios 0.999–1.006; p_TOST ≤ 8.5e-11 | **Supported** |
| **H3**: C = 32, equivalent | 4/4; ratios 0.998–1.007; p_TOST ≤ 5.8e-11 | **Supported** |
| **H4**: backend within [0.9, 1.1] and engine queue negligible | 4/4; backend ratios 1.006–1.014 | **Supported** |
| Frozen verdict | NOT REPLICATED AT THIS POWER (0/4) | — |
| Effect > 1.0 at C = 8 | All four X2a CIs exclude 1.0 | Descriptive only (not preregistered) |
| Locus of the delay | 83–93% gateway queue | Descriptive |
| Model and GPU invariance of the relative effect | Spread 0.0045; contrasts 0.998–1.004 | Descriptive; GPU is confounded with the platform |
| Arrival law explains the gap to v5 (1.565×) | Same load and ρ; cap saturation 2.0% vs 10.7% | **Inconclusive / untested**: no iid-arrival arm in X2 |

## Manuscript limitations

These are stated in the paper, §VIII.
- One operating point per platform, under one arrival law. The A2 stratified arrivals change the estimand relative
  to v5.
- Two 7B models, two GPUs, one vLLM version and configuration. GPU is confounded with host, network path and runner.
- Synthetic benign workload with two fixed competitor shapes.
- The benchmark's own single FCFS gateway.
- The positive "> 1.0" observation is descriptive and not multiplicity-controlled.
- The victim SLO is at its ceiling.
- The G0 operator was not blind to the G1 descriptive summaries; all analysis quantities were pinned beforehand.

## Remaining editorial TODOs

There are no TODO markers left in the PDF. The following are owner decisions.
1. **Authors, affiliations and acknowledgments.** The author block is anonymized for double-blind review. Restore it
   for camera-ready.
2. **AI-assistance statement.** A short statement is in the PDF. Confirm it against the venue policy
   (`docs/AI_ASSISTANCE_LOG.md` records the assistance).
3. **Public artifact archive and DOI**, if the venue requires one. Decide which derived data to release; raw
   per-request data are private by project policy. The v5 protocol and data should be released with it, because the
   paper's comparator is that unpublished study.
4. **Target venue.** `submission.pdf` has ≤ 10 pages of main text in IEEEtran two-column. Once a venue is chosen,
   verify these against its official call:
   - template, page limit and whether references are excluded;
   - appendix policy and anonymization rules;
   - whether an AI-use statement is required.

   Then port to the venue's template. MLSys, for example, uses its own template; this has not been done.
5. **Citation style.** IEEEtran does not print DOIs. Switch to a DOI-printing style if the venue wants them.
