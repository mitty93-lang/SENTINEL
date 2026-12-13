# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import csv
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from cryptography import x509
from cryptography.hazmat.primitives.serialization import Encoding
from tool import CREDIT, evaluate, service

HERE=Path(__file__).resolve().parent
AT="2026-12-13T00:00:00Z"


class AuditorTests(unittest.TestCase):
    def setUp(self):
        td=tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.root=Path(td.name)
        for p in HERE.glob("example-*.pem"):
            shutil.copy(p,self.root/p.name)
        self.p=self.root/"input.json"
        self.data=json.loads((HERE/"example-manifest.json").read_text())
        self.save()

    def save(self):
        self.p.write_text(json.dumps(self.data))

    def result(self, at=AT, days=30):
        return evaluate(self.p,at,days)

    def test_exact_identities_and_intermediate_chain(self):
        report=self.result()
        self.assertEqual(report["totals"],{"services":3,"verified":2,"needs_renewal":2})
        a,b,c=report["services"]
        self.assertEqual([r["status"] for r in (a,b,c)],["verified","verified","path_or_identity_failed"])
        self.assertEqual((a["chain_length"],b["chain_length"]),(3,3))

    def test_wrong_root(self):
        self.data["trust_roots"]="example-other-ca.pem";self.save()
        self.assertEqual(self.result()["totals"]["verified"],0)

    def test_endpoint_leaf_not_trust_root(self):
        self.data["trust_roots"]="example-leaf.pem";self.save()
        with self.assertRaisesRegex(ValueError,"CA certificate"):
            self.result()

    def test_no_intermediate(self):
        self.data["services"][0].pop("intermediates");self.save()
        self.assertEqual(self.result()["services"][0]["status"],"path_or_identity_failed")

    def test_historic_and_expired(self):
        self.assertEqual(self.result("2026-11-30T00:00:00Z")["services"][0]["status"],"not_yet_valid")
        self.assertEqual(self.result("2027-01-06T00:00:00Z")["services"][0]["status"],"expired")

    def test_renewal_boundary(self):
        self.assertEqual(self.result(days=22)["totals"]["needs_renewal"],0)
        self.assertEqual(self.result(days=23)["totals"]["needs_renewal"],2)

    def test_single_der(self):
        h=self.root/"leaf.der"
        h.write_bytes(x509.load_pem_x509_certificate((self.root/"example-leaf.pem").read_bytes()).public_bytes(Encoding.DER))
        self.data["services"][0]["leaf"]="leaf.der";self.save()
        self.assertEqual(self.result()["services"][0]["status"],"verified")

    def test_wrong_path_and_duplicate_ids(self):
        original=self.data["services"][0]["leaf"]
        self.data["services"][0]["leaf"]="../example-leaf.pem";self.save()
        with self.assertRaisesRegex(ValueError,"relative paths"):
            self.result()
        self.data["services"][0]["leaf"]=original
        self.data["services"][1]["id"]=self.data["services"][0]["id"];self.save()
        with self.assertRaisesRegex(ValueError,"repeated"):
            self.result()

    def test_reject_extra_pem_payload(self):
        leaf=self.root/"example-leaf.pem"
        leaf.write_bytes(leaf.read_bytes()+b"NOT A CERTIFICATE")
        with self.assertRaises(ValueError):
            self.result()

    def test_reject_urls_wildcards_and_unencoded_names(self):
        for s in ("https://demo.example","*.example","demo.example:443","münich.example","fe80::1%3"):
            with self.subTest(s=s),self.assertRaises(ValueError):
                service(s)

    def test_csv_and_exit_behavior(self):
        case=[sys.executable,str(HERE/"tool.py"),str(self.p),"--at",AT,"--format","csv","--require-current"]
        r=subprocess.run(case,text=True,capture_output=True)
        self.assertEqual(r.returncode,3)
        self.assertIn(CREDIT,r.stderr)
        rows=list(csv.DictReader(r.stdout.splitlines()))
        self.assertEqual(rows[0]["status"],"verified")
        self.assertEqual(len(rows[1]["manifest_sha256"]),64)
        self.p.write_text('{"services":[],"services":[]}')
        r=subprocess.run(case,text=True,capture_output=True)
        self.assertEqual((r.returncode,r.stdout),(2,""))

    def test_symlink_not_followed(self):
        try:
            (self.root/"linked.pem").symlink_to(self.root/"example-leaf.pem")
        except OSError:
            self.skipTest("OS did not permit a symlink in the fixture directory")
        self.data["services"][0]["leaf"]="linked.pem";self.save()
        with self.assertRaisesRegex(ValueError,"symlink"):
            self.result()
