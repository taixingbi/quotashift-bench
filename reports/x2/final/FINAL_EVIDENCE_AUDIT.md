# X2 final evidence audit: four platforms

**Date:** 2026-11-30.
**Authorization:** the owner's "QuotaShift X2 — Final Analysis Authorization" (Phase 2).
**Result: PASS. Every expected observation is present and valid. Nothing was repaired, rerun or excluded.**

- **How it was produced.** `scripts/x2_final_audit.py` is read-only and outcome-blind; it never reads a TTFT, ratio or
  SLO value. Its machine records are `FINAL_EVIDENCE_AUDIT.json` and `FINAL_EVIDENCE_AUDIT_MACHINE.md`, committed at
  `d816c19` **before** the frozen analysis was run.
- **Bugs found in the audit script itself.** The first run flagged two problems, and both were bugs in my script:
  - `git_dirty` is stored as the string list `['False']`, which the script read as truthy;
  - the G1 run-checksum lists are relative to `results/`, a base the script did not try.

  Both were fixed in the script, and the evidence was not touched. The rerun found no problems.

## 1. Platforms

| | g0m0 | g0m1 | g1m0 | g1m1 |
|---|---|---|---|---|
| Model @ revision | Qwen2.5-7B-Instruct @ `a09a3545` | Mistral-7B-Instruct-v0.3 @ `c170c708` | Qwen2.5-7B-Instruct @ `a09a3545` | Mistral-7B-Instruct-v0.3 @ `c170c708` |
| GPU, host | RTX 3090, gpu-node-2 (owned LAN) | RTX 3090, gpu-node-2 | NVIDIA L4, AWS g6.xlarge | NVIDIA L4, AWS g6.xlarge |
| Transport | X2-A4 wired, `10.10.10.2:8000` | X2-A4 wired | in-VPC runner (ECS) | in-VPC runner (ECS) |
| Token counter | frozen 16-worker | **X2-A3** sequential | frozen 16-worker | **X2-A3** sequential |
| vLLM | 0.17.1 | 0.17.1 | 0.17.1 | 0.17.1 |
| Stage approval | qualification: interactive; calA and main: X2-A5 `a5-20261129-dfb9a977` | X2-A6 `a6-20261130-3ab624a5` | interactive tokens (G1 in-VPC runner) | interactive tokens (G1 in-VPC runner) |

## 2. Qualification and calibration

| | g0m0 | g0m1 | g1m0 | g1m1 |
|---|---|---|---|---|
| Qualification (Phase 1 + Q0 + Q1, once) | **PASS** | **PASS** | **PASS** | **PASS** |
| Segments file | present | present | present | present |
| calA stage: blocks passed, cache resets verified, reruns | 6/6, 6/6, 0 | 6/6, 6/6, 0 | 6/6, 6/6, 0 | 6/6, 6/6, 0 |
| calA wall time | 82.5 min | 84.2 min | 83.3 min | 83.9 min |
| Selected **low** (frozen rule: realised control ρ closest to 0.43) | 205 tok/s | 215 tok/s | 10 tok/s | 10 tok/s |
| Realised control ρ_ctl at low (3 seeds) | 0.408 | 0.418 | 0.423 | 0.426 |
| Control SLO at low | 1.00 | 1.00 | 1.00 | 1.00 |
| Feasible (ρ ≥ 0.40, SLO ≥ 0.95); low = 5 stop | yes; not triggered | yes; not triggered | yes; n/a (G1 predates the rule) | yes; n/a |
| Phase pins (calA, main) | present | present | present | present |

**Operating points.** The low points differ about 20-fold in absolute rate between the GPUs. This is by design
(protocol §5, self-calibration). They are matched in realised slot demand, ρ_ctl = 0.41–0.43.

## 3. Frozen inputs, hashes, identities, pins

- `pin_v5`, `pin_x2` (X2 Freeze 1, with the protocol, `x2_analysis.py` and `build_x2.py`), `pin_x2_a3` (which
  re-verifies A2, X1 and A1), `pin_x2_a4`, `pin_x2_a5` and `pin_x2_a6`: **all pass**.
- **Per main cell:**
  - `synthetic_backend` is false;
  - the scenario id is `x2_<platform>_…`, with `protocol_version` 5;
  - the run manifests show the expected model and the server-reported revision, with vLLM 0.17.1;
  - `git_dirty` is `False` at run time.
- **Code commits per platform's main runs:** g0m0 `6bc281a`, g0m1 `7337039`, g1m0 `0148ad9`, g1m1 `2defa84`.
- **Server identity:** each platform's four main cells ran on **one** server start, equal to the main stage log's.

| | g0m0 | g0m1 | g1m0 | g1m1 |
|---|---|---|---|---|
| Server start (main) | 1795980370.21 | 1796039122.27 | 1795699350.33 | 1795797654.47 |

## 4. Main results: completeness (X2a–X2d)

| Cell | Design | Expected seeds | g0m0 | g0m1 | g1m0 | g1m1 |
|---|---|---|---|---|---|---|
| X2a | D vs S, gateway C = 8 | 23000–23023 (24) | 24/24 paired, 14/14 gates | 24/24, 14/14 | 24/24, 14/14 | 24/24, 14/14 |
| X2b | A/A-ind, gateway C = 8 | 24 | 24/24, 14/14 | 24/24, 14/14 | 24/24, 14/14 | 24/24, 14/14 |
| X2c | D vs S, direct | 23000–23009 (10) | 10/10, 14/14 | 10/10, 14/14 | 10/10, 14/14 | 10/10, 14/14 |
| X2d | D vs S, gateway C = 32 | 10 | 10/10, 14/14 | 10/10, 14/14 | 10/10, 14/14 | 10/10, 14/14 |
| Main stage (4 blocks) | | | 4/4 passed, 312.7 min | 4/4, 316.5 min | 4/4, 315.0 min | 4/4, 316.8 min |

- **Paired-run completeness.** Every seed of every cell has exactly one attack and one control run:
  68 seed-cells × 2 arms = 136 runs per platform, **544 runs** in all. Every run directory exists locally.
- **Missing or invalid observations: none.**
  - 0 nulls in the seven columns the frozen analysis consumes (user, backend and gateway-queue TTFT means, SLO
    success, competitor requests and offers, censoring).
  - 0 failed validity gates of any severity in any cell.
  - 0 reruns: no `__r2` block exists.
- **Cache-reset evidence.** All 4 main blocks and all 6 calA blocks per platform have `cache_reset_verified = true`.
  `prerun_cache_reset.json` is present in each of the 16 cell reports.
- **Engine-queue counters** (needed by H4): present in 544/544 runs.
- **Boundary snapshots:** 544/544 available, none at status `fail`. 2 of 48 g0m1 X2a arm snapshots are at status
  `flag`; all others pass. The frozen analysis reports flags and does not exclude on them.

## 5. Amendment compliance

| Amendment | Scope | Evidence | Result |
|---|---|---|---|
| X2-A2 (stratified competitor arrivals, main) | all 4 | `reports/x2_a2/A2_VALIDATION_<p>.json`: every gate count equal; A2 frozen offline freeze passed; A2 phase pins present | ✅ 4/4 |
| X2-A3 (sequential token counting, Mistral) | g0m1, g1m1 | `x2_counter_check.py`: both calA and main traces report the X2-A3 counter; Qwen platforms report the frozen counter | ✅ |
| X2-A4 (wired G0 transport) | g0m0, g0m1 | `x2_a4_validate.py --audit-results` on all 20 run directories per platform: every manifest used the wired URL | ✅ (n/a for G1) |
| X2-A5 / X2-A6 (operational pre-authorization) | G0 stages after g0m0 qualification | §6 | ✅ |

## 6. A5 / A6 authorization and deviation provenance

| Authorization | Scope | Outcome | Seal ↔ manifest | Audit log (committed = live) |
|---|---|---|---|---|
| `a5-20261129-fb90c407` | g0m0, g0m1 | **stopped** before the first step: false-positive concurrency gate (the `caffeinate` wrapper's command line matched). **No traffic.** | ✅ | ✅ |
| `a5-20261129-dfb9a977` | g0m0, g0m1 | 12/32 steps: g0m0 calA → main evidence all passed; **stopped** at `g0m1.changeover` (A5 flag-check defect; correct Mistral server; **no g0m1 traffic**) | ✅ | ✅ |
| `a6-20261130-3ab624a5` | g0m1 | **completed** 20/20 | ✅ | ✅ |

- Both stops are operational deviations, recorded in `docs/KNOWN_LIMITATIONS.md`, ADR-X2-A5 and ADR-X2-A6.
- No measured block was affected, no step was retried, and no parameter changed.
- Each authorization's committed audit log is byte-identical to the runner's live log.

## 7. Checksums

Every SHA-256 list was re-verified: the stage reports, run directories, qualification and AWS logs, the G1 retroactive
calA list, and the A5 and A6 evidence lists.

| | g0m0 | g0m1 | g1m0 | g1m1 |
|---|---|---|---|---|
| Lists, files verified | 4 lists, 1,498 | 5 lists, 1,500 | 5 lists, 1,502 | 5 lists, 1,518 |
| Mismatches, missing | 0, 0 | 0, 0 | 0, 0 | 0, 0 |
| G1 S3 mirror (`results/aws/`) copies equal | — | — | 1,376 / 1,376 | 1,376 / 1,376 |

## 8. Preservation and open items (not defects)

- **Raw evidence is git-ignored** (`results/x2_*`, `reports/x2/<p>/`). Commits hold the stage logs' hashes, the
  checksum lists, the A5/A6 evidence lists and the per-cell manifest and `summary.csv` hashes (the provenance manifest).
- **G1 raw data** also exist in S3, and the earlier evidence audit matched 3,287/3,287 objects.
- **G0 raw data exist only on this Mac.** `reports/backup/BACKUP_MANIFEST.json` was last refreshed on 2026-11-27,
  before G0. An off-machine backup is an **owner action** (recommended).
- **Earlier G1 descriptive summaries.** `reports/x2_a2/A2_MAIN_g1m*_DESCRIPTIVE.md` (2026-11-26 and 27) predate G0
  data collection, so the G0 operator was not blind to G1 descriptive outcomes. No analysis quantity changed after
  them (`ANALYSIS_SPEC_VERIFICATION.md` §4).
