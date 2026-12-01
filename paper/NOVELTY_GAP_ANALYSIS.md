# Novelty and related-work gap analysis (P1), 2026-12-01

**Scope.** This analysis uses only the 39 entries in `references.bib`. Each was verified against a source of record
(see `README.md`); no new reference was added in this revision. Statements about prior work describe each paper's
stated contribution at the level of its abstract and design. Where we say a measurement is missing, we mean that we
are not aware of one. That is not a proof of absence, and the paper phrases it the same way.

## 1. What is already established

| Question | Established by | What it means for X2 |
|---|---|---|
| **Token-based fairness.** Should LLM serving count tokens rather than requests, and weight input and output differently? | Sheng et al. (VTC) define token-weighted fairness with separate input and output weights and enforce it with a scheduler. Their work descends from weighted fair queueing (Demers et al.). | Not new in X2. X2 does not propose a fairness unit. It holds token budgets **equal** and measures what remains. |
| **Continuous batching.** Does a long request block short ones inside the engine? | Orca (iteration-level scheduling) and vLLM (PagedAttention); SGLang and DeepSpeed-FastGen use related designs. | Not new. X2 tests, at its load, whether the engine absorbs the decode-heavy competitor: H2 (direct path) and H4 (backend TTFT). |
| **Phase interference.** Do prefill and decode interfere? | Sarathi-Serve (chunked prefill); DistServe and Splitwise (disaggregation). | Different axis: phases inside the engine versus tenants before it. |
| **FCFS and concurrency-limited queues.** Why does waiting depend on more than mean load? | Little's law; Kingman's heavy-traffic approximation; Harchol-Balter's text. Waiting depends on the variability of arrivals and service, not only on means. | Not new. C3 is an empirical instance of the textbook point, reported descriptively. |
| **LLM scheduling and admission control.** Do length-aware or SLO-aware policies improve latency? | Length prediction (Zheng et al. response-length perception; S³; learning-to-rank LTR; FastServe's MLFQ). Queue management and SLO-aware serving (QLM; Llumnix; Andes). DNN serving systems (Clipper, INFaaS, Clockwork, AlpaServe). | Not new. These works design policies and evaluate them against baselines. Their shared premise is that long requests delay short ones in a shared queue; X2 measures the **size** of that premise. |
| **Shared-infrastructure interference** | The tail at scale; Heracles; Leverich & Kozyrakis; Li et al. Mostly hardware contention. | X2's contention point is logical (admission slots). |
| **Measurement rigor** | Mytkowicz et al.; Kalibera & Jones; Hoefler & Belli; Maricq et al. (fragility of small effects). Nosek et al. (preregistration). TOST (Schuirmann; Lakens). Holm. | X2 applies these. It does not invent them. |

## 2. What has not been demonstrated (as far as we know)

We found no prior work (within the literature above) that, under a **fixed, unmodified engine and gateway
configuration** with tenants **matched on authorized tokens**, does all of the following:

1. **Measures the residual cross-tenant TTFT effect of request shape** (decode-heavy vs short) with a seed-level
   interval estimate. Policy papers report improvements of their policy over baselines, not the size of the
   baseline's cross-tenant effect at equal budgets.
2. **Localizes the effect** to the admission layer versus the engine, using a factorial of binding cap, non-binding
   cap and direct path, with backend-vs-queue timestamps.
3. **Tests whether its size holds across models and GPUs,** with each platform independently qualified and
   calibrated to matched slot demand.
4. **Does this under preregistered tests that can return a negative answer,** with an A/A noise floor,
   instrumentation-invariance qualification and equivalence tests for the null claims.

## 3. Contributions, as framed in the paper

| ID | Contribution | Type | Evidence status | Explicitly **not** claimed |
|---|---|---|---|---|
| **C1** | Measurement and localization of gateway-side interference | measurement | confirmatory: H2–H4 (equivalence). Descriptive: R > 1 at C = 8; the 83–93% queue share | That gateway queueing is a new mechanism; that the engine has zero effect |
| **C2** | Four-platform preregistered evaluation with a negative primary magnitude result | replication / evaluation | confirmatory: H1 on 0/4; frozen verdict | That X2 exactly replicates v5; that v5 was wrong; that the mechanism is absent |
| **C3** | Similar mean slot occupancy coexisting with very different cap saturation and gateway waiting | descriptive, two-study comparison | descriptive only (Table IX full / VIII submission) | That arrival timing caused the gap; a new queueing result |
| **C4** | A controlled, reproducible measurement methodology for small serving-latency effects | methodology | executed and audited (pins, manifests, byte-identical reanalysis) | Inventing preregistration, TOST or A/A designs |

## 4. Positioning table in the paper

Table I (`tables_hand/tab_novelty.tex`) appears in both versions. It has seven rows: continuous batching; phase
interference; token-weighted fairness; length-aware scheduling; admission and SLO serving; queueing theory;
measurement rigor. Each row has two columns: "Establishes" and "This paper". It is hand-written: it summarizes the
literature and holds no data.

## 5. Honest assessment of the novelty risk

- **The mechanism is not new.** The novelty is in the measurement: its size, its location and its cross-platform
  stability, together with a preregistered negative result. A reviewer who values new mechanisms or systems will
  judge it low-novelty. A reviewer who values careful measurement, negative results and replication will judge it
  more favourably.
- **C3 is the most interesting finding and the weakest evidentially.** It rests on one cross-study comparison with
  confounds (arrival law, seeds, date, baseline TTFT). Turning it into a contribution with high novelty would require
  the preregistered arrival-law × shape study, which is not run here.
- **Venue fit.** The positioning fits best a measurement or reproducibility track, an empirical-systems venue that
  accepts negative results, or a workshop. A main-track MLSys acceptance depends on how the program committee weighs
  rigor against novelty. See `THREE_REVIEWER_ASSESSMENT.md`.
