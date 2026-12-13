# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import json,pathlib,subprocess,sys,tempfile,unittest
ROOT=pathlib.Path(__file__).resolve().parent
class Tests(unittest.TestCase):
    def setUp(self):
        self.d=json.loads((ROOT/"example.json").read_text());self.s=self.d["systems"][0];self.o=self.s["options"]
    def cli(self,n,raw=None):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"p";p.write_bytes(json.dumps(self.d).encode() if raw is None else raw)
            r=subprocess.run([sys.executable,str(ROOT/"tool.py"),str(p)],capture_output=True,timeout=10)
        self.assertEqual(r.returncode,n,r.stderr);self.assertIn(b"Adam Joseph Rivers",r.stderr);self.assertNotIn(b"Traceback",r.stderr)
        if n==2:self.assertEqual(r.stdout,b"");return
        j=json.loads(r.stdout);self.assertEqual(len(j["input_sha256"]),64);return j
    def issues(self):
        return [x["code"] for x in self.cli(1)["systems"][0]["findings"]]
    def test_disabled_network_order_does_not_block(self):
        self.assertEqual(self.cli(0)["status"],"match")
    def test_enabled_network_preempts_primary(self):
        self.o[-1]["enabled"]=True
        self.assertEqual(self.issues(),["primary_not_first_enabled","unapproved_enabled_option"])
    def test_unlisted_enabled_local_option(self):
        self.o.append(dict(id="other",kind="local",enabled=True))
        self.assertEqual(self.issues(),["unapproved_enabled_option"])
    def test_secure_boot_off(self):
        self.s["secure_boot"]=False;self.assertEqual(self.issues(),["secure_boot_off"])
    def test_approved_recovery_once(self):
        self.s["next"]="known-recovery";self.cli(0)
    def test_disabled_boot_next(self):
        self.s["next"]="network-default";self.assertEqual(self.issues(),["unapproved_boot_next"])
    def test_primary_virtual_kind_not_assumed_local(self):
        self.o[0]["kind"]="unknown"
        self.assertEqual(self.issues(),["primary_not_enabled_local","unapproved_enabled_option"])
    def test_no_primary_in_order(self):
        self.s["order"]=["known-recovery"];self.assertEqual(self.issues(),["primary_not_first_enabled"])
    def test_unknown_option(self):
        self.s["next"]="missing";self.cli(2)
    def test_duplicate_order_and_json(self):
        self.s["order"]*=2;self.cli(2);self.cli(2,b'{"schema":1,"schema":1}')
    def test_type_and_unknown_fields(self):
        self.s["secure_boot"]=1;self.cli(2)
        self.s["secure_boot"]=True;self.s["firmware_path"]="not-accepted";self.cli(2)
    def test_scale(self):
        self.d["systems"]=[dict(self.s,id=f"ws-{i}") for i in range(2000)]
        self.assertEqual(len(self.cli(0)["systems"]),2000)
