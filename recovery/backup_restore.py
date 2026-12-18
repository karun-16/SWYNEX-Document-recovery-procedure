
"""Local, checksum-verified backup, rollback, and recovery utilities.

All operations are explicit filesystem operations. Callers should use a dedicated
working directory; never point these functions at production data.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import zipfile
from pathlib import Path
from datetime import datetime, timezone


class RecoveryError(Exception):
    """Raised when a backup/recovery operation cannot be safely completed."""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build_manifest(source_dir: Path) -> dict:
    source_dir = Path(source_dir)
    if not source_dir.is_dir():
        raise RecoveryError(f"Source directory does not exist: {source_dir}")
    entries = {}
    for path in sorted(p for p in source_dir.rglob("*") if p.is_file()):
        rel = path.relative_to(source_dir).as_posix()
        entries[rel] = {"sha256": sha256_file(path), "size_bytes": path.stat().st_size}
    if not entries:
        raise RecoveryError("Source directory is empty; no backup created.")
    return {
        "manifest_version": 1,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "file_count": len(entries),
        "files": entries,
    }


def create_backup(source_dir: Path, backup_dir: Path) -> dict:
    """Copy source contents into a new backup directory and write its manifest."""
    source_dir, backup_dir = Path(source_dir), Path(backup_dir)
    if not source_dir.is_dir():
        raise RecoveryError(f"Source directory does not exist: {source_dir}")
    if backup_dir.exists() and any(backup_dir.iterdir()):
        raise RecoveryError(f"Backup destination is not empty: {backup_dir}")
    backup_dir.mkdir(parents=True, exist_ok=True)
    manifest = build_manifest(source_dir)
    for rel in manifest["files"]:
        target = backup_dir / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source_dir / rel, target)
    (backup_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    verify_backup(backup_dir)
    return manifest


def verify_backup(backup_dir: Path) -> dict:
    """Verify every manifest-listed file exists and matches its recorded hash."""
    backup_dir = Path(backup_dir)
    manifest_path = backup_dir / "manifest.json"
    if not manifest_path.is_file():
        raise RecoveryError("Backup manifest is missing.")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if not manifest.get("files"):
        raise RecoveryError("Backup manifest contains no file entries.")
    for rel, metadata in manifest["files"].items():
        # Reject absolute paths and traversal outside the backup directory.
        rel_path = Path(rel)
        if rel_path.is_absolute() or ".." in rel_path.parts:
            raise RecoveryError(f"Unsafe path in manifest: {rel}")
        candidate = backup_dir / rel_path
        if not candidate.is_file():
            raise RecoveryError(f"Backup file is missing: {rel}")
        actual = sha256_file(candidate)
        if actual != metadata["sha256"]:
            raise RecoveryError(f"Checksum mismatch for backup file: {rel}")
    return manifest


def restore_backup(backup_dir: Path, target_dir: Path, *, overwrite: bool = False) -> dict:
    """Restore verified backup files into target_dir.

    Existing target files are preserved unless overwrite=True. Files not present
    in the manifest are not deleted.
    """
    backup_dir, target_dir = Path(backup_dir), Path(target_dir)
    manifest = verify_backup(backup_dir)
    target_dir.mkdir(parents=True, exist_ok=True)
    for rel in manifest["files"]:
        source = backup_dir / rel
        target = target_dir / rel
        if target.exists() and not overwrite:
            # A matching file is already recovered; leave it untouched.
            if sha256_file(target) == manifest["files"][rel]["sha256"]:
                continue
            raise RecoveryError(f"Target already exists with different contents (set overwrite=True): {rel}")
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
    # Verify restored files against the backup manifest.
    for rel, metadata in manifest["files"].items():
        if sha256_file(target_dir / rel) != metadata["sha256"]:
            raise RecoveryError(f"Restored file failed checksum verification: {rel}")
    return manifest


def create_zip_archive(backup_dir: Path, archive_path: Path) -> Path:
    """Create a portable ZIP archive from a verified backup directory."""
    backup_dir, archive_path = Path(backup_dir), Path(archive_path)
    verify_backup(backup_dir)
    archive_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(p for p in backup_dir.rglob("*") if p.is_file()):
            archive.write(path, path.relative_to(backup_dir).as_posix())
    return archive_path
