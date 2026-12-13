# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import json,subprocess,sys,tempfile,unittest
from hashlib import sha256
from pathlib import Path
TOOL=Path(__file__).resolve().with_name("tool.py")
NS="http://schemas.android.com/apk/res/android"
FLAGS='android:debuggable="false" android:allowBackup="false" android:usesCleartextTraffic="false" android:testOnly="false"'
SPEC=f'<manifest xmlns:android="{NS}"><application {FLAGS}/></manifest>'
POL=dict(debuggable=False,allowBackup=False,usesCleartextTraffic=False,testOnly=False)
class CLI(unittest.TestCase):
    def run_cli(self,xml=SPEC,pol=POL,raw=None):
        with tempfile.TemporaryDirectory() as d:
            stage=Path(d); f=stage/"AndroidManifest.xml"; q=stage/"policy.json"
            f.write_text(xml); q.write_text(raw if raw is not None else json.dumps(dict(schema=1,declarations=pol)))
            p=subprocess.run([sys.executable,"-B",str(TOOL),str(f),str(q)],capture_output=True,text=True,timeout=15)
            self.assertIn("Adam Joseph Rivers",p.stderr)
            r=json.loads(p.stdout) if p.stdout else None
            if r:
                self.assertEqual(r.pop("manifest_sha256"),sha256(f.read_bytes()).hexdigest())
                self.assertEqual(r.pop("policy_sha256"),sha256(q.read_bytes()).hexdigest())
            return p.returncode,r
    def test_pass(self):
        rc,r=self.run_cli(); self.assertEqual((rc,r["needs_review"]),(0,0))
    def test_unique_namespace_prefix(self):
        rc,r=self.run_cli(SPEC.replace("xmlns:android=","xmlns:a=").replace(" android:"," a:"))
        self.assertEqual((rc,r["needs_review"]),(0,0))
    def test_mismatch(self):
        rc,r=self.run_cli(SPEC.replace('debuggable="false"','debuggable="true"'))
        self.assertEqual((rc,r["declarations"][1]["state"]),(1,"differs"))
    def test_absent_not_default(self):
        rc,r=self.run_cli(SPEC.replace('android:debuggable="false"',""))
        self.assertEqual((rc,r["declarations"][1]["state"]),(1,"not-declared"))
    def test_reference_not_assumed(self):
        rc,r=self.run_cli(SPEC.replace('debuggable="false"','debuggable="@bool/release_debug"'))
        self.assertEqual((rc,r["declarations"][1]["state"]),(1,"not-literal-boolean"))
    def test_context_no_value_disclosure(self):
        rc,r=self.run_cli(SPEC.replace("/>",' android:networkSecurityConfig="@xml/example_value"/>'))
        self.assertEqual((rc,r["context_attributes"]),(0,["networkSecurityConfig"]))
        self.assertNotIn("example_value",str(r))
    def test_two_apps(self):
        self.assertEqual(self.run_cli(SPEC.replace("</manifest>","<application/></manifest>")),(2,None))
    def test_doctype(self):
        self.assertEqual(self.run_cli("<!DOCTYPE manifest>"+SPEC),(2,None))
    def test_invalid_encoding(self):
        self.assertEqual(self.run_cli('<?xml version="1.0" encoding="ISO-8859-1"?>'+SPEC),(2,None))
    def test_unapproved_policy_key(self):
        self.assertEqual(self.run_cli(pol={"exported":True}),(2,None))
    def test_nonboolean_policy(self):
        self.assertEqual(self.run_cli(pol={"debuggable":"false"}),(2,None))
    def test_large_manifest(self):
        root=SPEC.replace("/>",">"+"<meta-data/>"*10000+"</application>")
        rc,r=self.run_cli(root)
        self.assertEqual((rc,r["needs_review"]),(0,0))
