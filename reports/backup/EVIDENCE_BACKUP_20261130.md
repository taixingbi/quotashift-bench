# Off-machine evidence backup: 2026-11-30 (verification report)

**Status: VERIFIED.** The copy and an independent destination re-hash both passed.
**Machine record:** `EVIDENCE_BACKUP_20261130.json`, which holds relative names, sizes, SHA-256 hashes and the
verification results. It contains no file contents.
**Tool:** `scripts/evidence_backup.py`. It only reads the sources, copies with `shutil.copy2`, and writes the package
once.

## Destination

| | |
|---|---|
| Medium | external USB SSD, volume `kingston`, 2.0 TB, APFS, device location **External**, a different device from the repository's internal disk (checked by device id) |
| Package | `/Volumes/kingston/quotashift-evidence-20261130/` (655 MB on disk) |
| Encryption | **No.** `docs/BACKUP_PLAN.md` asks for an encrypted medium, so see the owner decisions |
| Written | 2026-11-30 18:54 EST, from repository HEAD `82d6a85` |

## Contents (12,657 files, 601,440,872 bytes, plus a 45.8 MB git bundle)

| Group | Files | MB | Notes |
|---|---|---|---|
| `results/x2_g0m0`, `results/x2_g0m1` | 1,376 + 1,376 | 59.9 + 61.0 | **G0 raw runs**: calibration A and X2a–X2d. Not backed up anywhere before today |
| `reports/x2/g0m0`, `reports/x2/g0m1` | 136 + 138 | 2.3 + 2.4 | **G0** stage logs, cell reports, qualification segments, A5/A6 raw step logs, checksum lists |
| `results/x2_g1m0`, `results/x2_g1m1` | 1,376 + 1,376 | 31.8 + 31.8 | G1 raw runs (as analysed) |
| `reports/x2/g1m0`, `reports/x2/g1m1` | 131 + 147 | 2.3 + 4.7 | G1 stage logs, reports, AWS logs, diagnostics |
| `results/aws` | 3,287 | 77.7 | G1 S3 mirror |
| `reports/x2/cloudwatch` | 101 | 48.6 | CloudWatch exports (G1) |
| `results/v5_*`, `reports/v5` | 2,716 + 304 | 144.2 + 44.7 | v5 raw data (also the source for the v5-vs-X2 comparison) |
| `reports/x1`, `results/x1_g0m0` | 132 + 28 | 3.7 + 0.7 | X1 raw evidence |
| `archive`, `.x2_inputs`, `.local-archive`, `reports/x2_a3` | 1 + 2 + 2 + 2 | 43.0 | archives, X2 runner inputs, A3 reference |
| `infra` (state-bootstrap, terraform) | 7 | 0.1 | local Terraform state, plans and tfvars (private configuration; never committed) |
| `home/QuotaShift-backups` | 16 | 42.6 | v5 stage archives and Terraform state copies |
| `home/.quotashift` | 3 | 0.0 | A5/A6 live audit logs |
| `repo.bundle` | 1 | 45.8 | `git bundle --all` at `82d6a85`: every committed record and its history |

- **Excluded:** regenerable caches only (`.venv`, `__pycache__`, the mypy, ruff and pytest caches, `.terraform/`
  provider binaries, `node_modules`, `.DS_Store`) and runner lock files.
- **Reproducibility.** Every git-ignored file that the published analysis reads is included:
  - the 16 cell reports and the 544 X2a–X2d run directories;
  - QUALIFICATION, RATES and stage logs;
  - the v5 cells used for the operating-point comparison;
  - the checksum lists.

## Verification

| Check | Result |
|---|---|
| Files, source vs destination | 12,657 / 12,657 |
| Bytes | 601,440,872 / 601,440,872 |
| SHA-256 (hashed from the source before copying; destination re-hashed afterwards) | 0 mismatches |
| Missing files / unexpected files | 0 / 0 |
| Modification times preserved (`copy2`) | 0 mismatches |
| `git bundle verify` | OK (sha256 `a53ca79c…`) |
| Independent re-run (`--verify-only`, re-reads the drive) | OK |
| Previous manifest (`BACKUP_MANIFEST.json`, 2026-11-27, 3,842 files) | 0 missing now, 0 changed since, 0 absent from the package |
| Sources modified | none: copy is read-only from the source; provenance `--check` and pins pass afterwards |

**Caveat.** Both verification reads ran in the same session as the write, so the OS may have served them from cache.
For a cold read, unplug and re-plug the drive, then run:

```sh
uv run python scripts/evidence_backup.py --verify-only /Volumes/kingston/quotashift-evidence-20261130
```

The original evidence is untouched, and nothing was uploaded anywhere.

## Post-creation note (2026-11-30, C04)

- **An earlier rewrite.** In the first closeout session, `--verify-only` **rewrote `DEST_SHA256SUMS`** inside the
  package at 18:54:15, 8 s after the package was finalized at 18:54:07, with identical content: its 12,657 hashes equal
  `SOURCE_SHA256SUMS` line by line. No evidence file was affected.
- **The fix.** `--verify-only` is now strictly read-only (`verify(write=False)`), covered by
  `tests/unit/test_evidence_backup.py::test_verify_only_is_read_only`.
- **Re-verification in C04, read-only.** 12,657 of 12,657 files and 601,440,872 bytes, 0 mismatches, the bundle OK. A
  sorted file and timestamp listing of the package is identical before and after the run, and no file on the drive is
  newer than 19:00.
- **Encryption** is handled by the owner (decision D2).
