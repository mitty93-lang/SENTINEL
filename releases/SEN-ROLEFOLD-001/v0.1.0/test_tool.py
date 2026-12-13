# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parent
class TestCLI(unittest.TestCase):
    def setUp(self):
        self.data=json.loads((ROOT/"example.json").read_text())
    def run_cli(self, code, payload=None):
        with tempfile.TemporaryDirectory() as handle:
            path=Path(handle)/"packet"
            path.write_bytes(json.dumps(self.data).encode() if payload is None else payload)
            run=subprocess.run([sys.executable,str(ROOT/"tool.py"),str(path)],capture_output=True,text=True,timeout=10)
        self.assertEqual(run.returncode,code,run.stderr)
        self.assertIn("Adam Joseph Rivers",run.stderr)
        self.assertNotIn("Traceback",run.stderr)
        if code==2:
            self.assertEqual(run.stdout,"")
            return
        result=json.loads(run.stdout)
        self.assertEqual(len(result["input_sha256"]),64)
        return result
    def test_inherited_origin_and_conflict(self):
        r=self.run_cli(1)["roles"][2]
        self.assertEqual(r["unexpected"],[{"permission":"record.write","source_role":"author"}])
        self.assertEqual(r["conflicts"],[["record.approve","record.write"]])
    def test_remove_inappropriate_parent(self):
        self.data["roles"][2]["inherits"]=["reader"]
        self.assertEqual(self.run_cli(0)["status"],"pass")
    def test_missing_required(self):
        self.data["roles"][2]["direct"]=[]
        self.assertEqual(self.run_cli(1)["roles"][2]["missing_required"],["record.approve"])
    def test_unknown_parent(self):
        self.data["roles"][0]["inherits"]=["absent"]
        self.run_cli(2)
    def test_cycle(self):
        self.data["roles"][0]["inherits"]=["reviewer"]
        self.run_cli(2)
    def test_self_cycle(self):
        self.data["roles"][0]["inherits"]=["reader"]
        self.run_cli(2)
    def test_role_or_permission_duplicates(self):
        self.data["roles"][0]["direct"]*=2
        self.run_cli(2)
        self.data["roles"][0]["direct"].pop()
        self.data["roles"].append(self.data["roles"][0])
        self.run_cli(2)
    def test_required_policy_contradiction(self):
        self.data["roles"][0]["require"]=["other"]
        self.run_cli(2)
    def test_diamond_counts_once(self):
        self.data["roles"][2]["inherits"].append("reader")
        self.assertEqual(self.run_cli(1)["roles"][2]["effective_count"],3)
    def test_invalid_json_and_bounded_packet(self):
        for raw in (b'{"schema":1,"schema":1}',b'['*4000,b'x'*(8*1024*1024+1)):
            self.run_cli(2,raw)
    def test_iterative_long_chain(self):
        self.data["roles"]=[{"id":"r"+str(k),"inherits":["r"+str(k-1)] if k else [],"direct":["read"] if not k else [],"allow":["read"],"require":["read"]} for k in range(2000)]
        self.assertEqual(len(self.run_cli(0)["roles"]),2000)
    def test_repeat_conflict_pair(self):
        self.data["conflicts"].append(list(reversed(self.data["conflicts"][0])))
        self.run_cli(2)
