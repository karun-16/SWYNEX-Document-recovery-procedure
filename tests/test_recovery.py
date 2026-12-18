
import json
import tempfile
import unittest
from pathlib import Path

from recovery.backup_restore import (
    RecoveryError, create_backup, restore_backup, verify_backup, sha256_file
)


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.source = self.root / "source"
        self.source.mkdir()
        (self.source / "app.txt").write_text("known-good version\n", encoding="utf-8")
        (self.source / "nested").mkdir()
        (self.source / "nested" / "config.json").write_text('{"mode":"demo"}\n', encoding="utf-8")
        self.backup = self.root / "backup"
        create_backup(self.source, self.backup)

    def tearDown(self):
        self.temp.cleanup()

    def test_normal_backup_integrity(self):
        manifest = verify_backup(self.backup)
        self.assertEqual(manifest["file_count"], 2)
        self.assertEqual(sha256_file(self.backup / "app.txt"),
                         manifest["files"]["app.txt"]["sha256"])

    def test_rollback_restores_modified_working_copy(self):
        working = self.root / "working"
        restore_backup(self.backup, working)
        (working / "app.txt").write_text("damaged version\n", encoding="utf-8")
        restore_backup(self.backup, working, overwrite=True)
        self.assertEqual((working / "app.txt").read_text(encoding="utf-8"),
                         "known-good version\n")
        self.assertEqual(sha256_file(working / "app.txt"),
                         sha256_file(self.backup / "app.txt"))

    def test_recovery_restores_deleted_file(self):
        working = self.root / "working"
        restore_backup(self.backup, working)
        (working / "nested" / "config.json").unlink()
        restore_backup(self.backup, working)
        recovered = working / "nested" / "config.json"
        self.assertTrue(recovered.is_file())
        self.assertEqual(sha256_file(recovered),
                         sha256_file(self.backup / "nested" / "config.json"))

    def test_empty_source_rejected(self):
        from recovery.backup_restore import build_manifest
        empty = self.root / "empty"
        empty.mkdir()
        with self.assertRaisesRegex(RecoveryError, "empty"):
            build_manifest(empty)

    def test_tampered_backup_rejected(self):
        (self.backup / "app.txt").write_text("tampered\n", encoding="utf-8")
        with self.assertRaisesRegex(RecoveryError, "Checksum mismatch"):
            verify_backup(self.backup)

    def test_existing_target_is_not_overwritten_by_default(self):
        target = self.root / "target"
        target.mkdir()
        (target / "app.txt").write_text("keep me\n", encoding="utf-8")
        with self.assertRaisesRegex(RecoveryError, "already exists"):
            restore_backup(self.backup, target)
        self.assertEqual((target / "app.txt").read_text(encoding="utf-8"), "keep me\n")


if __name__ == "__main__":
    unittest.main()
