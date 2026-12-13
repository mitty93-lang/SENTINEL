import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from tool import CREDIT, audit, policy

M=Path("example-metadata.json").read_bytes()
P=Path("example-policy.json").read_bytes()

class Tests(unittest.TestCase):
    def check(self, **fields):
        d=json.loads(M); d.update(fields)
        return audit(json.dumps(d).encode(),P)

    def test_example(self):
        r=audit(M,P)
        self.assertTrue(r["pass"])
        self.assertEqual(r["policy_sha256"],hashlib.sha256(P).hexdigest())

    def test_mismatched_issuer(self):
        self.assertEqual(self.check(issuer="https://login.example.org/other")["findings"],
                         [{"field":"issuer","code":"issuer_mismatch"}])

    def test_invalid_urls(self):
        for endpoint in ("http://login.example.org/path","https://login.example.org@keys.example.org/",
                         "https://login.example.org:444/","https://login.example.org/a?x=1",
                         "https://login.example.org/a#fragment","https://login.example.org\\evil/",
                         "https://login.example.org\n"):
            with self.subTest(endpoint=endpoint):
                self.assertEqual(self.check(token_endpoint=endpoint)["findings"],
                                 [{"field":"token_endpoint","code":"invalid_endpoint"}])

    def test_exact_hosts_redacted_findings(self):
        for host in ("login.example.org.unapproved.example","sub.login.example.org"):
            with self.subTest(host=host):
                r=self.check(jwks_uri=f"https://{host}/keys")
                self.assertEqual(r["findings"],[{"field":"jwks_uri","code":"host_not_approved"}])
                self.assertNotIn(host,json.dumps(r))

    def test_combined_response_types(self):
        self.assertTrue(self.check(response_types_supported=["code","code id_token"])["pass"])
        x=self.check(response_types_supported=["code id_token"])
        self.assertIn({"field":"response_types_supported","code":"required_value_missing"},x["findings"])

    def test_unsigned_and_unlisted(self):
        r=self.check(id_token_signing_alg_values_supported=["none","RS256","HS256"])
        self.assertEqual({item["code"] for item in r["findings"]},{"unsigned_algorithm","algorithm_not_approved"})

    def test_required_fields(self):
        d=json.loads(M); d.pop("authorization_endpoint");d.pop("subject_types_supported")
        r=audit(json.dumps(d).encode(),P)
        self.assertEqual({i["code"] for i in r["findings"]},{"missing_endpoint","invalid_or_missing_list"})

    def test_pkce_and_grant(self):
        r=self.check(code_challenge_methods_supported=["plain"],grant_types_supported=["client_credentials"])
        self.assertEqual({i["field"] for i in r["findings"]},{"code_challenge_methods_supported","grant_types_supported"})

    def test_invalid_policies(self):
        for p in (P.replace(b'"RS256"',b'"none"'),P.replace(b'"keys.example.org"',b'"*.example.org"'),
                  P.replace(b'true',b'"yes"'),P.replace(b'"issuer":',b'"issuer":"x","issuer":')):
            with self.subTest(p=p),self.assertRaises(ValueError):
                policy(p)

    def test_actual_cli(self):
        cmd=[sys.executable,"tool.py"]
        r=subprocess.run(cmd+["example-metadata.json","example-policy.json"],capture_output=True,text=True,check=True)
        self.assertIn(CREDIT,r.stderr)
        self.assertTrue(json.loads(r.stdout)["pass"])
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"data.json"; path.write_bytes(M.replace(b'"S256"',b'"plain"'))
            self.assertEqual(subprocess.run(cmd+[str(path),"example-policy.json"],capture_output=True).returncode,1)
            path.write_text('[]')
            invalid=subprocess.run(cmd+[str(path),"example-policy.json"],capture_output=True)
            self.assertEqual((invalid.returncode,invalid.stdout),(2,b""))

    def test_nonselected_fields_never_emitted(self):
        self.assertNotIn("SECRET-TEST",json.dumps(self.check(vendor_note="SECRET-TEST")))
