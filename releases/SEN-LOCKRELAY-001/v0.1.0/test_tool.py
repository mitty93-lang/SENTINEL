# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import json,pathlib,subprocess,sys,tempfile,unittest
ROOT=pathlib.Path(__file__).resolve().parent
class Tests(unittest.TestCase):
    def setUp(self):
        self.p,self.s=[json.loads((ROOT/f).read_text()) for f in ("pins.json","example-sbom.json")]
        self.c=self.s["components"][0]
    def cli(self,code,raw=None):
        with tempfile.TemporaryDirectory() as d:
            p,s=pathlib.Path(d)/"p",pathlib.Path(d)/"s"
            p.write_text(json.dumps(self.p));s.write_bytes(json.dumps(self.s).encode() if raw is None else raw)
            r=subprocess.run([sys.executable,str(ROOT/"tool.py"),str(p),str(s)],capture_output=True,timeout=10)
        self.assertEqual(r.returncode,code,r.stderr);self.assertIn(b"Adam Joseph Rivers",r.stderr)
        self.assertNotIn(b"Traceback",r.stderr)
        if code==2:self.assertEqual(r.stdout,b"");return
        j=json.loads(r.stdout);self.assertEqual(len(j["input_sha256"]["sbom"]),64)
        return j["components"]
    def test_package_names_and_alternate_allowed_hash(self):
        self.c["hashes"][0]["content"]=self.p["pins"][0]["sha256"][1]
        self.assertEqual(self.cli(0)[0]["name"],"widget-utils")
    def test_missing_expected(self):
        self.s["components"].clear()
        self.assertEqual(self.cli(1)[0]["status"],"missing_component")
    def test_extra_component(self):
        self.p["pins"].clear()
        self.assertEqual(self.cli(1)[0]["status"],"not_approved")
    def test_wrong_version(self):
        self.c.update(version="1.2.4",purl="pkg:pypi/widget-utils@1.2.4")
        self.assertEqual(self.cli(1)[0]["status"],"version_differs")
    def test_wrong_hash(self):
        self.c["hashes"][0]["content"]="f"*64
        self.assertEqual(self.cli(1)[0]["status"],"unapproved_sha256")
    def test_good_and_unapproved_hash_still_review(self):
        self.c["hashes"].append({"alg":"SHA-256","content":"f"*64})
        self.assertEqual(self.cli(1)[0]["status"],"unapproved_sha256")
    def test_hash_missing_or_other_algorithm(self):
        self.c["hashes"]=[]
        self.assertEqual(self.cli(1)[0]["status"],"missing_sha256")
        self.c["hashes"]=[dict(alg="SHA-512",content="0"*128)]
        self.assertEqual(self.cli(1)[0]["status"],"missing_sha256")
    def test_conflicting_names_and_urls(self):
        self.c["purl"]="pkg:pypi/other@1.2.3";self.cli(2)
        self.c["purl"]="pkg:pypi/widget-utils@1.2.3?qualifier=x";self.cli(2)
    def test_nested_components_not_silently_ignored(self):
        self.c["components"]=[{}];self.cli(2)
    def test_repeated_normalized_rows(self):
        self.s["components"].append(dict(self.c,name="WIDGET--UTILS"));self.cli(2)
        self.s["components"].pop()
        self.p["pins"].append(dict(self.p["pins"][0],name="widget-utils"));self.cli(2)
    def test_duplicate_json_and_empty_inputs(self):
        self.cli(2,b'{"bomFormat":"CycloneDX","bomFormat":"CycloneDX"}')
        self.s["components"].clear();self.p["pins"].clear();self.cli(2)
    def test_large_reconciliation(self):
        a=self.p["pins"][0]
        self.p["pins"]=[dict(a,name="p"+str(i)) for i in range(10000)]
        self.s["components"]=[dict(self.c,name="p"+str(i),purl="pkg:pypi/p"+str(i)+"@1.2.3") for i in range(10000)]
        self.assertEqual(len(self.cli(0)),10000)
