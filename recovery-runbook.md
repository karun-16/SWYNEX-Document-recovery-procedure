
# Recovery Runbook — SWYNEX Task 04

## 1. Purpose and scope
This runbook documents a repeatable local procedure to back up, roll back, and recover files for the simulated demo web deployment exercise. It uses only the supplied synthetic practice dataset and generated temporary copies. It is not an approved production disaster-recovery plan.

## 2. Recovery objectives and assumptions
- **Data:** synthetic files in `inputs/`; the principal practice source is `practice-data.csv` (24 records, 5 fields).
- **Backup method:** file-level copy into a dedicated backup directory, with a JSON manifest containing relative paths, sizes, and SHA-256 checksums.
- **Integrity rule:** every file listed in the manifest must exist and match its recorded SHA-256 hash before restoration.
- **Restore rule:** existing target files are not overwritten unless the operator explicitly sets `overwrite=True`.
- **Recovery point:** the contents present when the backup was created.
- **RTO/RPO:** not specified by the task; no time or data-loss service-level guarantee is claimed.
- **Storage location:** local exercise folder only. A production design would require access controls, encryption, off-site/independent storage, retention, monitoring, and periodic restore drills.

## 3. Safety controls
1. Never run the exercise against a production directory or real customer/student data.
2. Keep the original `inputs/` folder unchanged.
3. Run destructive simulations only in temporary test directories.
4. Verify the backup manifest before restoring.
5. Do not overwrite existing files unless the recovery action explicitly requires it.
6. Do not store credentials, tokens, or personal information in the repository.

## 4. Backup procedure
1. Select the source directory (for this exercise, `inputs/`).
2. Create a new, empty backup destination.
3. Run `create_backup(source_dir, backup_dir)`.
4. The utility copies each file and writes `manifest.json`.
5. It immediately verifies every copied file against its SHA-256 entry.
6. Optionally package the verified directory as a ZIP using `create_zip_archive`.
7. Record the backup location and verification result.

**Success condition:** the backup manifest exists, every listed file exists, and all hashes match.

## 5. Rollback procedure
Rollback means returning a modified working copy to the known-good backup state:
1. Stop work on the affected working copy.
2. Verify the backup with `verify_backup`.
3. Restore to the working directory using `restore_backup(..., overwrite=True)`.
4. Compare restored file hashes with the backup manifest.
5. Resume only after all checks pass.

This exercise does not overwrite the original `inputs/` directory.

## 6. File recovery procedure
For a missing file:
1. Identify the missing relative path.
2. Verify the backup.
3. Restore the backup into the working directory.
4. Confirm the file exists and its SHA-256 matches the manifest.
5. Record the result in the recovery log.

Files outside the manifest are not deleted during restoration.

## 7. Integrity failure procedure
If verification reports a missing file or checksum mismatch:
1. Do not restore from that backup.
2. Preserve the failed backup for investigation.
3. Locate another independently verified backup.
4. Re-run verification before recovery.
5. Document the failed backup and selected recovery source.

## 8. Validation tests
The automated validation runner records expected and observed results in `outputs/validation-results.csv`:
- T01 normal backup and integrity check.
- T02 rollback of a modified working copy.
- T03 recovery of a deleted file.
- T04 empty source rejection.
- T05 tampered backup rejection.

## 9. Reproduction
Requires Python 3.10+; no third-party packages are needed.

```powershell
python -m unittest discover -s tests -v
python recovery/run_validation.py
```

## 10. Limitations
This exercise is a local file-level simulation. It does not implement database backup, transaction logs, cloud snapshots, multi-region failover, infrastructure-as-code recovery, encryption/key escrow, immutable storage, access-control policy, retention scheduling, monitoring/alerting, or live-service failover. A real deployment would require environment-specific recovery objectives, threat modelling, and a tested operational plan.
