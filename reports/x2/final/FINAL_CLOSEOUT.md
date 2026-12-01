# QuotaShift X2: final research closeout

**Date:** 2026-11-30.
**Authorization:** the owner's "QuotaShift X2 — Final Research Closeout" (P0–P4).
**Status: CLOSED (2026-11-30 19:2x EST).**
- **Research complete.** The data are backed up off-machine and verified.
- **AWS idle network path removed** (owner decision D1). Remaining owner-only items are in §6.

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
| Provenance (SHA-256) | `PROVENANCE_SHA256.json` (analysis snapshot, `82d6a85`); `PROVENANCE_SHA256_CLOSEOUT.json` (closeout, `fbfe7c7`); **`PROVENANCE_SHA256_FINAL.json` (final state, after D1; use this for `--check`)** |

## 3. Data backup (P0)

**VERIFIED.**
- **Destination:** external USB SSD `kingston`, package `quotashift-evidence-20261130/`.
- **Totals:** 12,657 files and 601,440,872 bytes, with SHA-256 and timestamps equal at source and destination, plus
  a verified git bundle of the full history.
- **Previous manifest:** all 3,842 files of the 11-27 manifest are present and unchanged.
- **Originals:** untouched. Nothing was uploaded.
- **Open items:** the drive is **not encrypted**, and a cold re-verification after re-plugging is recommended (§6).

## 4. AWS (P1; D1 executed)

- **Removed on 2026-11-30**, via the reviewed targeted plan and nothing else: the NAT gateway
  `nat-08714c32f4a46174f`, its Elastic IP and the private default route. Execution log:
  `docs/X2_AWS_CLOSEOUT_COST_AUDIT.md` §4.
- **Verified:**
  - 0 NAT gateways, 0 EIPs, 0 NAT routes;
  - Terraform state consistent: the full destroy preview went from 63 to 60;
  - the S3 gateway endpoint, S3 evidence, ECR images and Terraform state are preserved;
  - other projects' resources are unchanged.
- **Saving:** **$1.20/day (about $36.50/month)**. Idle spend before removal was about $3.7, from 11-27 22:13 to
  12-01 00:21 UTC.
- **Remaining QuotaShift recurring cost:** about **$0.78/month** (Route 53 hosted zone $0.50, ECR images $0.28, S3 and
  logs ≈ $0). These are configuration-based estimates; billing was not verified (D4).
- **Caution:** the configuration still declares NAT mode, so a routine `terraform apply` would recreate it (plan shows
  3 to add).

## 5. Reproducing

```sh
uv sync
for s in pin_v5 pin_x2 pin_x2_a3 pin_x2_a4 pin_x2_a5 pin_x2_a6; do uv run python scripts/$s.py --check; done
uv run python scripts/x2_final_audit.py                    # outcome-blind evidence audit
uv run python scripts/x2_analysis.py --reports reports/x2 --experiments experiments/x2 --out <dir>   # frozen analysis
uv run python scripts/x2_final_descriptive.py              # descriptive tables + figures
uv run python scripts/x2_v5_operating_point.py             # v5 vs X2 operating points
uv run python scripts/x2_final_manifest.py --check --file reports/x2/final/PROVENANCE_SHA256_FINAL.json
uv run pytest -q && uv run ruff check src tests scripts && uv run mypy src/quotashift
```

- **Raw inputs are git-ignored.** To restore them from the backup:
  - copy `quotashift-evidence-20261130/repo/*` into a clone;
  - `git clone repo.bundle` recreates the history;
  - `home/*` belongs under `~`.
- **Verifying the restored copy:**
  `uv run python scripts/evidence_backup.py --verify-only <package>`.
- **Frozen analysis output.** Today's run reproduced byte-identically.

## 6. Owner decisions (ruled 2026-11-30, "X2 Final Closeout — Revised Authorization")

| # | Decision | Ruling | Status |
|---|---|---|---|
| D1 | Remove the X2 NAT gateway, EIP and route | **approved** | ✅ done and verified (§4) |
| D2 | Encrypt the backup drive | **owner only** | open, owner action; the drive was not modified by Claude |
| D3 | Root access keys and local AWS credentials | **not authorized** | untouched; only the limited roles were used |
| D4 | Cost-allocation tags and Cost Explorer | **not authorized** | untouched; costs are estimates from configuration |
| D5 | Revised paper wording (review D1–D3) | **accepted** | preserved as committed |
| D6 | Follow-up research direction | **deferred**, document only | §8; nothing pre-registered or run |

**Still open, owner only:**
- the drive encryption (D2);
- optionally, a cold re-verification after re-plugging, using the read-only `evidence_backup.py --verify-only`;
- optionally, a full teardown that keeps S3 and ECR, which needs a new authorization.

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

## 8. Deferred follow-up direction (D6: documentation only; not pre-registered, not scheduled)

**The question X2 leaves open.** At the same model, GPU, offered load and slot demand, v5 (iid, bunched competitor
arrivals) showed 1.57× and X2 (stratified arrivals, A2) showed 1.08×. Does the competitor's *arrival timing*, rather
than its request shape alone, determine how much FCFS-gateway interference an equal-budget tenant can cause?

**A possible design, for a future protocol.** Nothing here is a commitment, and nothing has been run.
- Within one platform, cross the arrival law (iid uniform vs stratified, and possibly a burst law) with D vs S at
  C = 8, holding offered load and slot demand fixed.
- Add one or more load levels.
- Pre-register:
  - the threshold;
  - the primary contrast: the arrival-law × shape interaction on the log TTFT ratio;
  - n, from a power analysis on the X2 and v5 variances.
- Reuse the frozen measurement apparatus.
- Keep it attack-side only, as before: no defenses, no schedulers.

## 9. Closeout execution log (2026-11-30 EST)

| Block | Start–end | Duration | Validation evidence |
|---|---|---|---|
| C01 state backup and dependency review | 19:20:39–19:21:11 | 0.5 min | state copy `research-20261201T002040Z.tfstate` (sha256 `0dc08a86…`); drift "No changes"; saved plan = exactly 3 expected deletes; dependency check clean |
| C02 removal | 19:21:11–19:22:44 | 1.6 min | nothing running (ASG 0/0, ECS 0); apply of the reviewed plan file, exit 0 |
| C03 verification | 19:23:01–19:23:34 | 0.6 min | NAT deleted (00:21:32Z); EIPs 0; NAT routes 0; state 60 to destroy (was 63); other projects unchanged |
| C04 artifacts and checksums | 19:23:34–19:24:19 | 0.8 min | backup re-verified read-only (12,657 / 601,440,872 bytes; drive listing unchanged); provenance intact except the `evidence_backup.py` fix; pins 6/6; frozen analysis byte-identical; evidence audit PASS |
| C05 closeout report | 19:24:19–about 19:30 | about 6 min | this report; ADR-X2-CLOSEOUT-2; final provenance manifest; tests, ruff and mypy |

**Total:** about 10 min, against a preliminary ETA of 17–35 min.
