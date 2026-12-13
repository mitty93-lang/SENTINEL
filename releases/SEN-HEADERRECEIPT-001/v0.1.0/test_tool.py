# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import json,pathlib,subprocess,sys,tempfile,unittest
ROOT=pathlib.Path(__file__).resolve().parent
class Tests(unittest.TestCase):
    def setUp(self):
        self.d=json.loads((ROOT/"example.json").read_text());self.c=self.d["captures"][0];self.h=self.c["headers"]
    def cli(self,code,raw=None):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"p";p.write_bytes(json.dumps(self.d).encode() if raw is None else raw)
            r=subprocess.run([sys.executable,str(ROOT/"tool.py"),str(p)],capture_output=True,timeout=10)
        self.assertEqual(r.returncode,code,r.stderr);self.assertIn(b"Adam Joseph Rivers",r.stderr);self.assertNotIn(b"Traceback",r.stderr)
        if code==2:self.assertEqual(r.stdout,b"");return
        j=json.loads(r.stdout);self.assertEqual(len(j["input_sha256"]),64);return j
    def err(self):
        return self.cli(1)["captures"][0]["findings"]
    def test_mixed_case_exact_floor(self):
        self.h[1][1]="NoSnIfF";self.cli(0)
    def test_hsts_below_floor(self):
        self.h[0][1]="max-age=31535999; includeSubDomains"
        self.assertEqual(self.err(),["strict-transport-security:hsts_below_minimum"])
    def test_hsts_duplicate_directive(self):
        self.h[0][1]+="; max-age=0"
        self.assertEqual(self.err(),["strict-transport-security:invalid_hsts"])
    def test_hsts_subdomains_missing(self):
        self.h[0][1]="max-age=31536000"
        self.assertEqual(self.err(),["strict-transport-security:hsts_no_subdomains"])
    def test_duplicate_header_lines(self):
        self.h.append(self.h[2])
        self.assertEqual(self.err(),["referrer-policy:multiple_header_lines"])
    def test_incorrect_referrer_and_nosniff(self):
        self.h[2][1]="unsafe-url";self.h[1][1]="none"
        self.assertEqual(self.err(),["x-content-type-options:expected_nosniff","referrer-policy:referrer_not_approved"])
    def test_bad_cache(self):
        for value in ("public, no-store","no-cache","no-store=1"):
            self.h[3][1]=value
            self.assertEqual(self.err(),["cache-control:expected_no_store_without_public"])
    def test_multiple_cache_fields(self):
        self.h[3][1]="private";self.h.append(["cache-control","no-store"]);self.cli(0)
    def test_status_and_scheme_do_not_substitute(self):
        self.c["status"]=304
        self.assertEqual(self.cli(1)["profiles_missing_successful_https_evidence"],["internal-docs"])
        self.c.update(status=200,scheme="http")
        self.assertEqual(self.err(),["not_successful_https_evidence"])
    def test_required_profile_missing(self):
        self.d["profiles"].append(dict(self.d["profiles"][0],id="other"))
        self.assertEqual(self.cli(1)["profiles_missing_successful_https_evidence"],["other"])
    def test_cookie_header_and_control_bytes_rejected(self):
        self.h.append(["Set-Cookie","fictional"]);self.cli(2);self.h.pop()
        self.h[1][1]="nosniff\nnot-accepted";self.cli(2)
        self.cli(2,b'{"schema":1,"schema":1}')
    def test_scale(self):
        self.d["captures"]=[dict(self.c,id="c"+str(i)) for i in range(10000)]
        self.assertEqual(len(self.cli(0)["captures"]),10000)
