# Three-reviewer assessment of the submission version (P4), 2026-12-01

**What was reviewed:** `submission.pdf` (11 pages; main text ends on page 10, before the references). The full-length
`main.pdf` was available as the "extended version".

**Who wrote it:** the revising assistant, written as three independent skeptical reviewers. This is a simulation, not
external peer review. Scores are deliberately not uniform.

**Scale:** strong reject / weak reject / borderline / weak accept / accept.

**Labels used throughout:**
- **[W]** fixable by writing alone.
- **[E]** needs new experiments, which are not run here.

---

## Reviewer A: novelty and related work

**Summary:** Equal-token-budget tenants behind a capped FCFS gateway. A preregistered four-platform test of a large
TTFT effect fails; a small gateway-local effect remains.

**Main strengths**
1. Honest, explicit positioning. Table I and §II say what is not new: batching, token fairness, length-aware
   scheduling and queueing theory. The paper does not overclaim.
2. The gap is specific and plausible: the residual effect of request shape at equal authorized tokens, its location,
   and its cross-platform stability, under preregistered tests.
3. Preregistered negative results are rare in ML systems, so the paper has some value as a calibration point for the
   length-aware-scheduling literature, whose premise it sizes.

**Major weaknesses**
1. **The mechanism is textbook.** A long-holding request delaying others in a capped FCFS queue follows from
   Little's law and multi-server queueing. The paper's novelty is a magnitude measurement at one operating point per
   platform. The measured magnitude is small (about 8%, 5–16 ms) and SLO-neutral. "Gateway queueing matters little at
   moderate load" is useful, but it is a narrow contribution for a main-track systems venue. [W partly: frame it as a
   measurement or replication paper. E: a load sweep would make the magnitude informative.]
2. **C3 is the most novel finding, but it is descriptive and rests on one cross-study pair.** A reviewer wants it
   tested. [E]
3. **No comparison with what a token-aware scheduler would do.** The paper sizes the gap that VTC and LTR target but
   never shows whether that gap is worth closing at realistic loads. [E, and out of scope for an attack-side study;
   the paper says so.]

**Minor weaknesses**
- Table I is dense at column width. A reader may want one line on what each cited system measured. [W]
- The related work could mention LLM serving benchmarks and load generators. No such entry is in the verified
  bibliography; adding one requires verified sources. [W]
- "Deployed-style" FCFS gateways are asserted to be common, without a citation. The text now says "simple, widely
  used policy". This is still uncited. [W]

**Likely questions**
- Do production gateways (per-tenant queues, token-rate limiters) show the effect at all?
- What would the effect be at ρ ≈ 0.7–0.9?
- Is the claim "we are not aware of a controlled measurement" checked against benchmark papers?

**Changes required**
- [W] Add one or two verified citations on gateway or rate-limit designs, or remove "widely used".
- [W] Sharpen the one-sentence takeaway for practitioners in the abstract.

**Tentative recommendation: weak reject (main track) / accept (measurement or reproducibility track).**
The work is rigorous and honest, but the incremental knowledge at one moderate operating point is limited for a
main-track novelty bar.

---

## Reviewer B: experimental design and causal identification

**Main strengths**
1. A clean factorial isolates locus: binding cap, A/A, direct path, non-binding cap. Together with the timestamp
   decomposition, "admission, not engine" is well identified at this load.
2. Token budgets are matched exactly and verified per request. Victims are identical between arms, and attack and
   control share a block and a server process.
3. Instrumentation invariance is qualified per platform, and the validity gates are frozen.
4. The A2 change is now disclosed up front (abstract, §I, §III) with a precise list of what was kept and what changed.
   The paper no longer calls itself an exact replication.

**Major weaknesses**
1. **The replication is confounded by its own amendment.**
   - The leading explanation of the 1.565 → 1.08 gap is the arrival law that A2 changed.
   - The paper also lists seeds, load selection, instrumentation and date as differences.
   - So the study cannot say whether v5's magnitude fails to generalize or was never targeted.
   - The paper handles this honestly, but the scientific yield of the replication is reduced. [E: an i.i.d.-arrival
     X2a arm on g0m0, preregistered.]
2. **One operating point per platform,** chosen near ρ_ctl 0.43, where the cap is reached 2–5% of the time. The
   design almost guarantees a small effect at this point. [E: a load sweep through the saturation knee.]
3. **GPU is confounded with host, network path and runner.** The "similar across GPUs" observation compares whole
   platforms. Model is the only cleanly crossed factor. [W: already stated. E: to fix it.]
4. **Synthetic workload.** Fixed shapes, `ignore_eos` and Poisson victims. [E]

**Minor weaknesses**
- Calibration used i.i.d. arrivals and the main stage used A2, so the main-stage ρ_ctl drifted (0.47 vs 0.42 on the
  L4). This is disclosed. [W]
- The direct path differs from the gateway path in more than the cap (runner concurrency limit). This is disclosed.
  [W]
- The v5 comparator is unpublished and cannot be inspected by reviewers. [W/artifact: release it with the artifact.]

**Likely questions**
- Why was A2 not also applied to calibration? (The frozen rate selection was kept to avoid re-selection; this could be
  stated in one more sentence.)
- Could the stratified law itself be what makes the cap rarely bind, by construction?
- Why were 24 seeds chosen when power was computed for the v5 effect?

**Changes required**
- [W] One sentence on why calibration was not re-run under A2. The source is the A2 review §4: the frozen rate
  selection stands and is not re-selected.
- [E] Before claiming any generality about magnitude: an arrival-law × shape study and a load sweep.

**Tentative recommendation: borderline (leaning weak reject).**
Internally the design is excellent. Externally the causal yield is limited by the single operating point and the A2
confound, both of which the paper acknowledges rather than resolves.

---

## Reviewer C: statistical methodology and reproducibility

**Main strengths**
1. **Preregistration done properly.** Hypotheses, thresholds, n, seeds and analysis code were hash-pinned. Amendments
   are dated with their estimand effect. An outcome-blind audit came before the analysis. There were no interim looks.
2. **Correct tests for the claims made.** One-sided superiority for H1, TOST for the "no effect" claims, Holm within
   fixed families, seeds as units, and an A/A noise floor checking resolvability.
3. **The negative result is reported without spin.** Exact intervals, adjusted p-values and the frozen verdict are
   given. The "R > 1" observation is explicitly not preregistered and not multiplicity-controlled.
4. **Reproducibility.** Every printed number is regenerated from full-precision frozen JSON with equality assertions.
   SHA-256 manifests are provided, and the reanalysis is byte-identical.

**Major weaknesses**
1. **The H2/H3 margin [0.8, 1.25] is too wide to discriminate the X2a effect.** By the frozen classification, X2a is
   itself "equivalent". The paper states this clearly, but the confirmatory evidence that the effect is specific to
   the binding cap therefore rests on descriptive contrasts. [W: disclosed. E: a tighter preregistered margin.]
2. **The descriptive ratio-of-ratio Welch intervals treat seed-sharing cells as independent.** This is disclosed as
   approximate. A paired or bootstrap interval would be better, but it would be a new analysis. Per the restrictions
   it is not added. [W: disclosure only.]
3. **Heterogeneity was a planned threat (τ = 0.2 → power 0.59), but no heterogeneity estimate is reported.** The
   ratios span 0.0045, which makes heterogeneity visibly negligible. A formal τ estimate would be post hoc. [W:
   disclosure is adequate.]

**Minor weaknesses**
- Holm-adjusted p-values are computed by the paper's generator, not taken from the frozen output. The decisions are
  frozen and reproduced, and this is disclosed in the Table V caption. [W]
- The power analysis assumes the v5 noise estimates. The X2 noise was smaller, which is fine but could be noted. [W]
- The raw per-request records are not released. Reviewers must trust the manifests. [artifact policy]

**Likely questions**
- What are the H1 p-values to more digits? (1 − 9.7e-9 etc. are in the matrix. "> 0.9999" is adequate in the paper.)
- Would a mixed model over platforms change anything? (Not preregistered; it should not be added.)

**Changes required**
- [W] None blocking. Optionally: one sentence in §IV-F noting that Holm-adjusted p-values are a presentation
  transform of the frozen unadjusted values. This is already in the Table V caption.

**Tentative recommendation: weak accept.**
The statistical practice is above the norm for the venue. The weaknesses are disclosed, and none invalidates a
stated claim.

---

## Synthesis

| Weakness | Raised by | Fixable by writing? | Needs new experiments? |
|---|---|---|---|
| Textbook mechanism; narrow novelty | A | partly (venue choice, framing) | a load sweep would raise the yield |
| A2 confounds the magnitude comparison | B | disclosure is done | yes: a preregistered i.i.d. vs stratified arm |
| One operating point | A, B | no | yes: a load sweep |
| GPU confounded with platform | B | disclosure is done | yes: the same host with a different GPU |
| Synthetic workload | A, B | no | yes: trace-driven or EOS-terminated |
| Wide H2/H3 margin | C | disclosure is done | yes: a tighter preregistered margin |
| Approximate Welch contrasts | C | disclosure is done | no (a new analysis, deliberately not added) |
| Unpublished v5 comparator | B | artifact release | no |
| Uncited "widely used FCFS gateway" | A | yes (verified citation or rewording) | no |
| Why calibration was not re-run under A2 | B | yes (one sentence) | no |

**Overall:** a borderline paper for a main-track MLSys venue. Novelty and external validity are the main barriers;
rigor and honesty are the main assets. It is a strong candidate for a measurement, reproducibility or
negative-results track, or a workshop.

**Applied in this revision:** the two writing-only items marked "yes" in the table.
- "Widely used" is reduced to a descriptive phrase.
- The calibration sentence is added.

See `SUBMISSION_READINESS_REPORT.md` §5.
