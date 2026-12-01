# Reviewer self-assessment: simulated skeptical MLSys review (2026-12-01)

This review was written after the major revision, against the compiled 13-page `main.pdf`. It is a self-assessment
by the revising assistant, not an external review, and it should be read as a checklist of likely objections.

## Summary of the submission

The paper is a preregistered replication of an earlier single-platform finding: under equal authorized token
budgets, a decode-heavy tenant raised other tenants' TTFT by 1.57× behind a capped FCFS gateway. The replication used
a 2 × 2 of models (Qwen2.5-7B, Mistral-7B) and GPUs (RTX 3090, L4), with one calibrated operating point per platform.

**Results:**
- **Primary hypothesis (> 1.25×):** fails on all four platforms, with tight intervals (R = 1.075–1.079).
- **Secondary hypotheses:** equivalence on the direct path and at C = 32, and an unchanged backend, all hold.
- **Descriptive findings:**
  - the residual ~8% penalty is mostly gateway queueing;
  - it is similar across platforms;
  - v5 and X2 had matched mean occupancy but very different time at cap.

## Strengths

1. **Unusually rigorous methodology for a systems paper.**
   - Preregistration with hash pins and an outcome-blind audit before analysis.
   - A per-platform instrumentation-invariance qualification and an A/A noise floor at the operating point.
   - Seeds as units, explicit TOST equivalence, and Holm control.
   - Every number regenerable from frozen outputs.
2. **An honest negative primary result.** The paper does not spin the H1 failure. It reports exact intervals, the
   resolvability check and the frozen verdict.
3. **A clean locus decomposition.** The four-cell design (binding cap, A/A, direct, non-binding cap) plus the
   timestamp decomposition makes "gateway, not engine" well supported at this operating point.
4. **A useful measured discrepancy (C3).** Matched ρ and mean occupancy with 5.4× different time at cap is a concrete,
   practitioner-relevant warning against capacity planning on means. It is correctly labelled descriptive.
5. **Cross-platform design.** It includes heterogeneous hardware (consumer vs data-center GPU, on-prem vs cloud).

## Weaknesses

1. **Limited novelty of the mechanism.** That long-holding requests delay others in a capped FCFS queue is textbook
   queueing. The paper says so, but a reviewer may still ask what is learned beyond magnitude at one point. The
   strongest new content (C3) is descriptive and rests on one cross-study comparison.
2. **One operating point per platform.**
   - There is no load dose-response, so the effect is characterized at a moderate ρ (~0.43 control), where caps rarely
     bind.
   - A reviewer will say the interesting regime, near saturation, is exactly the one not measured.
3. **The arrival law changed the estimand (A2), so the replication is not exact.**
   - The design change that may explain the null (stratified vs iid arrivals) was introduced for operational
     reasons.
   - A skeptic could argue X2 replicated a *different* experiment and then reported it as a failed replication. The
     paper discloses this prominently, but it weakens the replication framing.
4. **Small models, one engine, one version.** Two 7B models on vLLM 0.17.1 with one configuration. There is no
   tensor parallelism, no multi-replica routing, no production gateway, and no other engine (SGLang, TensorRT-LLM).
5. **Synthetic workload.** The paper uses fixed 64/256 vs 64/64 shapes, `ignore_eos`, and Poisson victims. There is no
   trace-driven workload, so external validity to production multi-tenant serving is limited.
6. **The H2/H3 equivalence margin is wide relative to the effect.** [0.8, 1.25] would accept the X2a effect itself.
   The revision discloses this, but the confirmatory evidence that the effect is *specific* to the binding cap
   therefore rests on descriptive contrasts.
7. **GPU is confounded with platform.** The host, network path and runner differ, so the "relative effect is
   invariant across GPUs" observation is weak. No interaction test was preregistered.
8. **Length.** The body is ~11.3 pages in IEEE two-column. That exceeds typical MLSys and systems limits, and
   §IV–§V are dense.
9. **An unpublished prior study is the comparator.** The 1.565× baseline is from an internal, unpublished protocol,
   which reviewers cannot inspect. It must be released with the artifact.

## Potential rejection reasons (ranked)

1. **"Negative result with limited generality."** A single moderate operating point and a textbook mechanism. An
   MLSys PC may judge the contribution too narrow for a full paper, and better suited to a workshop or a
   reproducibility or measurement track.
2. **"The replication is confounded by its own amendment."** A2 changed the arrival law, and the leading explanation
   of the gap is exactly that change. A reviewer may ask for the iid-arrival arm before accepting any conclusion
   about the earlier effect.
3. **"No actionable systems contribution."** The paper explicitly evaluates no mitigation. The recommendations are
   reasonable but unevaluated.
4. **"Toy workload."** Synthetic tenants, fixed shapes and two 7B models.
5. **Format.** Over length for the venue, and not in the venue template.

## What would most strengthen the paper (requires new work; not done in this revision)

- **A preregistered arrival-law × shape study at fixed load and slot demand** (iid vs stratified vs bursty). This
  directly tests C3's candidate explanation.
- **A load sweep at C = 8** through the saturation knee, on at least one platform.
- **One trace-driven workload,** or production-like length distributions with EOS termination.
- **A tighter, preregistered equivalence margin** for the direct and C = 32 cells, sized to the X2a effect.
- **Releasing the v5 protocol and data** with the artifact, so the comparator is inspectable.

## Editorial items remaining for the authors

- Authors, affiliations and acknowledgments (currently anonymized for double-blind review).
- The venue template and page limit: about 1.5 pages must be trimmed for a 10-page limit. Candidates:
  - condense §V-D and §V-E (A3, campaign logistics) into the threats section;
  - move Fig. 1(b) and Table II to an appendix;
  - merge Table VII into the text.
- The public artifact archive or DOI, and a decision on which derived data to release.
- A DOI-printing bibliography style, if the venue requires it.
- Confirm the AI-assistance statement against the venue policy.
