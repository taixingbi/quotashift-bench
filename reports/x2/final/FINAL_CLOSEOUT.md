# QuotaShift X2: final research closeout

**Date:** 2026-11-30.
**Authorization:** the owner's "QuotaShift X2 — Final Research Closeout" (P0–P4).
**Status:**
- **Research complete.** The data are backed up off-machine and verified.
- **AWS cleanup is planned but not executed.** It awaits the owner.

## 1. Outcome in one paragraph

All four pre-registered platforms (Qwen2.5-7B and Mistral-7B-v0.3 on an RTX 3090 and an NVIDIA L4) were qualified,
calibrated and measured with no reruns, and all evidence passed an outcome-blind audit. The frozen analysis, run
unchanged, gives **NOT REPLICATED AT THIS POWER**:

| Hypothesis | Result |
|---|---|
| H1, the primary (D vs S at gateway C = 8 > 1.25×) | not supported on any platform; observed 1.075–1.079×, 95 % CIs exclude 1.25 |
| H2, the direct path, equivalent | holds 4/4 |
| H3, C = 32, equivalent | holds 4/4 |
| H4, backend unchanged and engine queue negligible | holds 4/4 |

**Descriptive reading.** The mechanism's signature appears on all four platforms: a small effect only under a binding
gateway cap, carried by gateway queueing. Its magnitude is far below v5's 1.565×. v5's effect was measured at the same
load and slot demand but with bunched (iid) competitor arrivals, whereas X2 used stratified arrivals (A2). The causal
role of the arrival law is **untested**.

## 2. Deliverables

| Item | Location |
|---|---|
| Evidence audit (outcome-blind, PASS) | `reports/x2/final/FINAL_EVIDENCE_AUDIT.md` (+ `.json`, `_MACHINE.md`) |
| Spec verification (before any outcome) | `reports/x2/final/ANALYSIS_SPEC_VERIFICATION.md` (`d816c19`) |
| Confirmatory analysis (frozen) | `reports/x2/ANALYSIS_X2.{json,md}` |
| Statistical report | `reports/x2/final/FINAL_STATISTICAL_ANALYSIS.md` |
| Paper drafts (Results, Discussion) | `reports/x2/final/PAPER_RESULTS_DISCUSSION.md` |
| Final statistical and paper review (10 checks; discrepancies D1–D3) | `reports/x2/final/FINAL_PAPER_STATISTICAL_REVIEW.md` |
| v5 vs X2 operating points | `reports/x2/final/V5_X2_OPERATING_POINT.md` (+ `.json`, `tables/v5_x2_operating_point.csv`) |
| Tables and figures | `reports/x2/final/tables/`, `reports/x2/final/figures/` |
| Backup verification report and manifest | `reports/backup/EVIDENCE_BACKUP_20261130.{md,json}` |
| AWS inventory, costs, cleanup and rollback plan | `docs/X2_AWS_CLOSEOUT_COST_AUDIT.md` |
| Provenance (SHA-256) | `PROVENANCE_SHA256.json` (analysis snapshot, `82d6a85`); `PROVENANCE_SHA256_CLOSEOUT.json` (this closeout) |

## 3. Data backup (P0)

**VERIFIED.**
- **Destination:** external USB SSD `kingston`, package `quotashift-evidence-20261130/`.
- **Totals:** 12,657 files and 601,440,872 bytes, with SHA-256 and timestamps equal at source and destination, plus
  a verified git bundle of the full history.
- **Previous manifest:** all 3,842 files of the 11-27 manifest are present and unchanged.
- **Originals:** untouched. Nothing was uploaded.
- **Open items:** the drive is **not encrypted**, and a cold re-verification after re-plugging is recommended (§6).

## 4. AWS (P1)

- **Idle QuotaShift spend:** the NAT gateway plus its public IPv4 cost **$1.20/day, about $36.50/month**. About $3.7 has
  accrued since G1 ended on 11-27.
- **Removal:** a targeted Terraform removal of 3 resources (NAT, EIP, NAT route) eliminates that. It has been
  previewed non-destructively and comes with a rollback.
- **Remaining:** about $0.78/month (Route 53 hosted zone $0.50, ECR images $0.28, S3 and logs ≈ $0). An optional full
  teardown that keeps S3 and ECR leaves about $0.28/month.
- **Nothing executed.**

## 5. Reproducing

```sh
uv sync
for s in pin_v5 pin_x2 pin_x2_a3 pin_x2_a4 pin_x2_a5 pin_x2_a6; do uv run python scripts/$s.py --check; done
uv run python scripts/x2_final_audit.py                    # outcome-blind evidence audit
uv run python scripts/x2_analysis.py --reports reports/x2 --experiments experiments/x2 --out <dir>   # frozen analysis
uv run python scripts/x2_final_descriptive.py              # descriptive tables + figures
uv run python scripts/x2_v5_operating_point.py             # v5 vs X2 operating points
uv run python scripts/x2_final_manifest.py --check --file reports/x2/final/PROVENANCE_SHA256_CLOSEOUT.json
uv run pytest -q && uv run ruff check src tests scripts && uv run mypy src/quotashift
```

- **Raw inputs are git-ignored.** To restore them from the backup:
  - copy `quotashift-evidence-20261130/repo/*` into a clone;
  - `git clone repo.bundle` recreates the history;
  - `home/*` belongs under `~`.
- **Verifying the restored copy:**
  `uv run python scripts/evidence_backup.py --verify-only <package>`.
- **Frozen analysis output.** Today's run reproduced byte-identically.

## 6. Owner decisions still required

| # | Decision | Recommendation |
|---|---|---|
| 1 | **Approve the AWS NAT/EIP removal** (exact plan: `docs/X2_AWS_CLOSEOUT_COST_AUDIT.md` §3 step 1; first a read-only `state-backup`) | approve: saves $1.20/day; rollback in minutes; no data affected |
| 2 | Optional full AWS teardown keeping S3 and ECR (requires `terraform state rm`) | later, or never: saves only about $0.50/month |
| 3 | **Encrypt the backup drive** (Finder → Encrypt "kingston", APFS in-place) and store it away from the Mac | do it: the evidence includes server logs with private addresses |
| 4 | Cold re-verification of the backup after re-plugging (`evidence_backup.py --verify-only`) | do it once |
| 5 | **Remove the root user's access keys** from this Mac's default AWS CLI profile | do it: the repository never needs root, and the least-privilege roles worked for everything here |
| 6 | Billing verification. The tag-filtered budget reports $0, which is implausible; either activate the `Project` cost-allocation tag or approve one Cost Explorer query (about $0.01) | optional |
| 7 | Accept the revised paper wording (review D1–D3): the "moderate load" explanation is withdrawn, and the arrival-law difference is stated as measured and untested | accept |
| 8 | Whether to pre-register a follow-up comparing arrival laws (iid vs stratified) at fixed slot demand | the open scientific question |

## 7. Limitations (summary; full lists in `FINAL_STATISTICAL_ANALYSIS.md` §4 and `docs/KNOWN_LIMITATIONS.md`)

- **Load.** One operating point per platform and one arrival law (A2). The X2 estimand differs from v5's, so the
  magnitudes are not directly comparable.
- **Confounding.** GPU is confounded with host, network path and runner; model is the only cleanly crossed factor.
- **Blinding.** The G0 operator saw the G1 descriptive summaries, but no analysis quantity changed after them.
- **G0 operations.** G0 stages ran under the A5/A6 operational pre-authorization, with two documented stops before
  traffic.
- **Victim SLO** is at its ceiling.
- **Inventory coverage.** Other AWS regions were not inspectable with the least-privilege roles, and billing data
  were not verified.
