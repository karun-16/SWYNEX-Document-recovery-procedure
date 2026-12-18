
# SWYNEX — Task 04: Document Recovery Procedure

A local, reproducible backup, rollback, and recovery exercise for a simulated demo web deployment. All inputs are synthetic; no production system, cloud account, credentials, or real personal data is used.

## Deliverables
- `recovery-runbook.md` — operator-facing backup, rollback, recovery, and integrity-failure procedure.
- `recovery/backup_restore.py` — checksum-verified backup and restore utilities.
- `tests/` — automated unit tests.
- `recovery/run_validation.py` — executes realistic scenarios and writes evidence-backed results.
- `outputs/validation-results.csv` — expected, observed, pass/fail, and evidence for each case.
- `evidence/validation-run.txt` — test-run summary and observed outcomes.

## Input-to-output workflow
1. Preserve the supplied source files in `inputs/`.
2. Generate a backup in a temporary directory with a SHA-256 manifest.
3. Verify backup integrity.
4. Simulate a modified file and roll it back in a temporary working copy.
5. Simulate a deleted file and recover it from backup.
6. Confirm empty sources and tampered backups are rejected.
7. Save validation results and readable evidence.

## Reproduce
Requires Python 3.10+ and uses only the Python standard library.

```powershell
python -m unittest discover -s tests -v
python recovery/run_validation.py
```

## Inputs
`inputs/practice-data.csv`, `inputs/data-dictionary.csv`, `inputs/mock-input.json`, and `inputs/validation-template.csv` are supplied synthetic practice materials. They are preserved as inputs and are not edited by the tests.

## Safety and limitations
All destructive simulations use temporary directories. Do not point the scripts at production paths. This is a local file recovery demonstration, not a production disaster recovery solution. RTO/RPO, off-site replication, encryption, retention, database recovery, cloud failover, and operational monitoring are outside scope. See `recovery-runbook.md`.
