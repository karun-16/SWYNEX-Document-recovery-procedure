
"""Run real backup/rollback/recovery scenarios and write evidence CSV/logs."""
from __future__ import annotations

import csv
import hashlib
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from recovery.backup_restore import (
    RecoveryError, create_backup, restore_backup, verify_backup, sha256_file
)


def digest(path: Path) -> str:
    return sha256_file(path)


def main() -> int:
    source = ROOT / "inputs"
    out_dir = ROOT / "outputs"
    evidence_dir = ROOT / "evidence"
    out_dir.mkdir(exist_ok=True)
    evidence_dir.mkdir(exist_ok=True)
    results = []

    def record(test_id, case, expected, observed, passed, evidence):
        results.append({
            "test_id": test_id, "test_case": case, "expected": expected,
            "observed": observed, "pass_fail": "PASS" if passed else "FAIL",
            "evidence": evidence
        })

    with tempfile.TemporaryDirectory(prefix="swynex-recovery-") as temp:
        work = Path(temp)
        # T01: normal backup and manifest verification.
        backup = work / "backup"
        try:
            manifest = create_backup(source, backup)
            verified = verify_backup(backup)
            ok = verified["file_count"] == manifest["file_count"] and verified["file_count"] >= 1
            record("T01", "Normal backup and integrity check",
                   "Backup created; every file matches manifest SHA-256",
                   f"Verified {verified['file_count']} files; all SHA-256 checks passed",
                   ok, "Temporary backup manifest and checksum verification")
        except Exception as exc:
            record("T01", "Normal backup and integrity check",
                   "Backup created; every file matches manifest SHA-256",
                   f"{type(exc).__name__}: {exc}", False, "Temporary backup")

        # T02: rollback a changed file in a copied working tree.
        try:
            working = work / "working-rollback"
            restore_backup(backup, working)
            rel = "practice-data.csv"
            known_good = digest(backup / rel)
            (working / rel).write_text("SIMULATED DAMAGE - NOT ORIGINAL DATA\n", encoding="utf-8")
            restore_backup(backup, working, overwrite=True)
            restored_hash = digest(working / rel)
            ok = restored_hash == known_good
            record("T02", "Rollback modified working copy",
                   "Restore returns modified file to its known-good SHA-256",
                   f"Restored hash matches backup: {ok}",
                   ok, "Temporary working copy; before/after hash comparison")
        except Exception as exc:
            record("T02", "Rollback modified working copy",
                   "Restore returns modified file to its known-good SHA-256",
                   f"{type(exc).__name__}: {exc}", False, "Temporary rollback scenario")

        # T03: recover a deleted file from verified backup.
        try:
            working = work / "working-recovery"
            restore_backup(backup, working)
            rel = "practice-data.csv"
            (working / rel).unlink()
            restore_backup(backup, working)
            recovered = working / rel
            ok = recovered.is_file() and digest(recovered) == digest(backup / rel)
            record("T03", "Recover deleted file",
                   "Missing file is restored and matches backup SHA-256",
                   f"File exists and hash matches backup: {ok}",
                   ok, "Temporary deleted-file recovery; checksum comparison")
        except Exception as exc:
            record("T03", "Recover deleted file",
                   "Missing file is restored and matches backup SHA-256",
                   f"{type(exc).__name__}: {exc}", False, "Temporary recovery scenario")

        # T04: empty source must be rejected.
        try:
            empty = work / "empty"
            empty.mkdir()
            try:
                create_backup(empty, work / "empty-backup")
                observed, ok = "Unexpectedly accepted empty source", False
            except RecoveryError as exc:
                observed, ok = f"Rejected as expected: {exc}", True
            record("T04", "Empty source validation",
                   "Reject empty source; do not create a misleading backup",
                   observed, ok, "Temporary empty directory test")
        except Exception as exc:
            record("T04", "Empty source validation",
                   "Reject empty source; do not create a misleading backup",
                   f"{type(exc).__name__}: {exc}", False, "Temporary empty-source test")

        # T05: a tampered backup must fail verification.
        try:
            tampered = work / "tampered-backup"
            shutil.copytree(backup, tampered)
            (tampered / "practice-data.csv").write_text("TAMPERED COPY\n", encoding="utf-8")
            try:
                verify_backup(tampered)
                observed, ok = "Unexpectedly accepted checksum mismatch", False
            except RecoveryError as exc:
                observed, ok = f"Rejected as expected: {exc}", True
            record("T05", "Backup integrity violation",
                   "Reject altered backup file when SHA-256 differs from manifest",
                   observed, ok, "Temporary tampered backup; manifest comparison")
        except Exception as exc:
            record("T05", "Backup integrity violation",
                   "Reject altered backup file when SHA-256 differs from manifest",
                   f"{type(exc).__name__}: {exc}", False, "Temporary integrity test")

    result_path = out_dir / "validation-results.csv"
    with result_path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=[
            "test_id", "test_case", "expected", "observed", "pass_fail", "evidence"
        ])
        writer.writeheader()
        writer.writerows(results)

    passed = sum(row["pass_fail"] == "PASS" for row in results)
    failed = len(results) - passed
    log = [
        "SWYNEX Task 04 — Recovery validation evidence",
        f"Test cases: {len(results)}",
        f"Passed: {passed}",
        f"Failed: {failed}",
        f"Overall: {'PASS' if failed == 0 else 'FAIL'}",
        "",
        "All destructive simulations ran inside a temporary directory.",
        "Original inputs were not modified.",
        "",
    ]
    for row in results:
        log.append(f"{row['test_id']} {row['test_case']}: {row['pass_fail']}")
        log.append(f"  Expected: {row['expected']}")
        log.append(f"  Observed: {row['observed']}")
        log.append(f"  Evidence: {row['evidence']}")
    (evidence_dir / "validation-run.txt").write_text("\n".join(log) + "\n", encoding="utf-8")
    print("\n".join(log))
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
