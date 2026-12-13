# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import json,pathlib,subprocess,sys,tempfile,unittest
ROOT=pathlib.Path(__file__).resolve().parent
class Tests(unittest.TestCase):
    def setUp(self):
        self.d=json.loads((ROOT/"example.json").read_text())
        self.g=self.d["guests"][0];self.h=self.d["hosts"][0]
    def cli(self,code,raw=None):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"p";p.write_bytes(json.dumps(self.d).encode() if raw is None else raw)
            r=subprocess.run([sys.executable,str(ROOT/"tool.py"),str(p)],capture_output=True,timeout=10)
        self.assertEqual(r.returncode,code,r.stderr);self.assertIn(b"Adam Joseph Rivers",r.stderr);self.assertNotIn(b"Traceback",r.stderr)
        if code==2:self.assertEqual(r.stdout,b"");return
        j=json.loads(r.stdout);self.assertEqual(len(j["input_sha256"]),64);return j
    def test_exact_snapshot_age_and_budget(self):
        r=self.cli(0);self.assertEqual(r["hosts"][0]["vm_vcpus"],4)
    def test_offline_required(self):
        for mode in ("internal","nat","bridged","unknown"):
            self.g["network"]=mode
            self.assertIn("network_not_disabled",self.cli(1)["guests"][0]["findings"])
    def test_workspace_sharing(self):
        self.g.update(shared_folders=True,clipboard=True)
        self.assertEqual(self.cli(1)["guests"][0]["findings"],["host_folder_sharing","clipboard_sharing"])
    def test_old_snapshot(self):
        self.g["snapshot"]["date"]="2026-11-27"
        self.assertEqual(self.cli(1)["guests"][0]["findings"],["old_baseline_snapshot"])
    def test_future_snapshot(self):
        self.g["snapshot"]["date"]="2026-12-06"
        self.assertEqual(self.cli(1)["guests"][0]["findings"],["snapshot_after_cutoff"])
    def test_no_snapshot(self):
        self.g["snapshot"]=None
        self.assertEqual(self.cli(1)["guests"][0]["findings"],["no_baseline_snapshot_record"])
    def test_host_overallocation(self):
        self.g.update(vcpus=3,memory_mib=2049)
        self.assertEqual(self.cli(1)["hosts"][0]["findings"],["vcpu_budget_exceeded","memory_budget_exceeded"])
    def test_split_host_capacity_not_combined(self):
        self.d["hosts"].append(dict(self.h,id="second",vm_cpu_budget=2))
        self.g["host"]="second";self.cli(0)
    def test_bad_guest_hosts_and_duplicates(self):
        self.g["host"]="unknown";self.cli(2)
        self.g["host"]=self.h["id"];self.d["guests"].append(self.g);self.cli(2)
    def test_boolean_and_malformed_date(self):
        self.g["vcpus"]=True;self.cli(2)
        self.g["vcpus"]=2;self.d["as_of"]="2026-11-31";self.cli(2)
    def test_extra_input_and_duplicate_json(self):
        self.g["command"]="not-accepted";self.cli(2)
        self.cli(2,b'{"schema":1,"schema":1}')
    def test_scale(self):
        self.d["guests"]=[dict(self.g,id="g"+str(i),vcpus=1,memory_mib=128) for i in range(10000)]
        self.assertEqual(self.cli(1)["hosts"][0]["vm_vcpus"],10000)
