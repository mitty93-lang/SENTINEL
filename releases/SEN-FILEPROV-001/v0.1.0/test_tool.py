# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

TOOL = Path(__file__).resolve().with_name("tool.py")


class ProvenanceTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "bundle"
        self.root.mkdir()
        (self.root / "parts").mkdir()
        (self.root / "parts/a.bin").write_bytes(bytes(range(256)) * 4097)
        (self.root / "empty").touch()
        self.record = self.root.parent / "receipt.json"

    def cli(self, command, *args):
        return subprocess.run([sys.executable, str(TOOL), command, str(self.root), *args],
                              capture_output=True, text=True, timeout=25)

    def capture(self):
        return self.cli("capture", "--producer", "Release desk", "--reference", "test-build")

    def baseline(self):
        run = self.capture()
        self.assertEqual(run.returncode, 0, run.stderr)
        self.record.write_text(run.stdout)
        return json.loads(run.stdout)

    def check(self):
        return self.cli("verify", str(self.record))

    def test_round_trip(self):
        baseline = self.baseline()
        self.assertIn("Adam Joseph Rivers", self.capture().stderr)
        self.assertEqual(self.capture().stdout, self.record.read_text())
        self.assertEqual(baseline["files"]["parts/a.bin"]["sha256"],
                         hashlib.sha256((self.root / "parts/a.bin").read_bytes()).hexdigest())
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(json.loads(result.stdout)["match"])

    def test_same_size_replacement(self):
        self.baseline()
        p = self.root / "parts/a.bin"
        p.write_bytes(b"x" * p.stat().st_size)
        result = self.check()
        self.assertEqual(result.returncode, 1)
        self.assertEqual(json.loads(result.stdout)["changed"], ["parts/a.bin"])

    def test_missing_and_added(self):
        self.baseline()
        (self.root / "empty").unlink()
        (self.root / "new").touch()
        result = self.check()
        self.assertEqual(result.returncode, 1)
        data = json.loads(result.stdout)
        self.assertEqual((data["missing"], data["unexpected"]), (["empty"], ["new"]))

    def test_symlink_is_not_followed(self):
        self.baseline()
        p = self.root / "empty"
        p.unlink()
        p.symlink_to(self.record)
        result = self.check()
        self.assertEqual(result.returncode, 1)
        self.assertEqual(json.loads(result.stdout)["unsupported"], {"empty": "symlink"})
        self.assertEqual(self.capture().returncode, 2)

    def test_directory_symlink(self):
        self.baseline()
        (self.root / "elsewhere").symlink_to(self.root.parent, target_is_directory=True)
        result = self.check()
        self.assertEqual(result.returncode, 1)
        self.assertEqual(json.loads(result.stdout)["unsupported"], {"elsewhere": "symlink"})

    def test_fifo_is_not_opened(self):
        self.baseline()
        os.mkfifo(self.root / "queue")
        result = self.check()
        self.assertEqual(result.returncode, 1)
        self.assertEqual(json.loads(result.stdout)["unsupported"], {"queue": "non_regular"})

    def test_reject_duplicate_json(self):
        self.record.write_text('{"schema":1,"schema":2}')
        self.assertEqual(self.check().returncode, 2)
        self.assertIn("duplicate JSON key", self.check().stderr)

    def test_reject_invalid_digest_and_traversal(self):
        b = self.baseline()
        for name, sha in (("../secret", "0" * 64), ("empty", "bad"), ("a//b", "0" * 64)):
            b["files"] = {name: {"size": 0, "sha256": sha}}
            self.record.write_text(json.dumps(b))
            self.assertEqual(self.check().returncode, 2)

    def test_moved_bundle(self):
        self.baseline()
        relocated = self.root.with_name("relocated")
        self.root.rename(relocated)
        self.root = relocated
        self.assertEqual(self.check().returncode, 0)

    def test_empty_tree(self):
        (self.root / "empty").unlink()
        (self.root / "parts/a.bin").unlink()
        self.assertEqual(self.capture().returncode, 2)

    def test_ten_thousand_files(self):
        d = self.root / "records"
        d.mkdir()
        for i in range(10_000):
            (d / str(i)).write_text(str(i))
        data = self.baseline()
        self.assertEqual(len(data["files"]), 10_002)
        self.assertEqual(self.check().returncode, 0)

    def test_spaces_and_unicode(self):
        (self.root / "parts" / "release é.txt").write_bytes(b"ok")
        self.assertIn("parts/release é.txt", self.baseline()["files"])
        self.assertEqual(self.check().returncode, 0)


if __name__ == "__main__":
    unittest.main()
