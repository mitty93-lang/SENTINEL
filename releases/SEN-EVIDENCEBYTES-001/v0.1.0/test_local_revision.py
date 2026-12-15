# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parent

class LocalRevisionTests(unittest.TestCase):
    def setUp(self):
        directory=tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root=Path(directory.name)
        self.case=json.loads((ROOT/"example.json").read_text())
        id=self.case["evidence"][0]["id"].lower()
        self.map=self.root/"map.json"
        self.map.write_text(json.dumps({id:"artifact.txt"}))
        self.case["reviews"][2]["sha256"]=self.case["evidence"][0]["sha256"]
        self.packet=self.root/"case.json"
        self.packet.write_text(json.dumps(self.case))
        self.file=self.root/"artifact.txt"
        shutil.copyfile(ROOT/"example-evidence.txt",self.file)

    def run_cli(self):
        return subprocess.run([sys.executable,str(ROOT/"tool.py"),str(self.packet),
                               "--file-map",str(self.map),"--require-ready"],capture_output=True,text=True)

    def test_matching_revision(self):
        result=self.run_cli()
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(json.loads(result.stdout)["local_revision_checks"][0]["status"],"match")

    def test_changed_revision_blocks_readiness(self):
        self.file.write_text("new bytes")
        result=self.run_cli()
        self.assertEqual(result.returncode,1,result.stderr)
        self.assertEqual(json.loads(result.stdout)["local_revision_checks"][0]["status"],"mismatch")

    def test_missing_and_relative_escape_rejected(self):
        self.file.unlink()
        self.assertEqual(self.run_cli().returncode,1)
        data=json.loads(self.map.read_text())
        self.map.write_text(json.dumps({next(iter(data)):"../artifact.txt"}))
        self.assertEqual(self.run_cli().returncode,2)
