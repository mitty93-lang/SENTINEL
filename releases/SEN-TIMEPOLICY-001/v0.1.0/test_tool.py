import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from tool import CREDIT,audit,policy

C=Path("example.conf").read_bytes()
P=Path("policy.json").read_bytes()

class Tests(unittest.TestCase):
    def findings(self, raw):
        return [x["code"] for x in audit(raw,P)["findings"]]

    def test_example(self):
        q=audit(C,P)
        self.assertTrue(q["pass"])
        self.assertEqual(q["qualifying_sources"],2)
        self.assertEqual(q["configuration_sha256"],hashlib.sha256(C).hexdigest())

    def test_names_normalized(self):
        self.assertTrue(audit(C.replace(b"time-primary.example.org",b"TIME-PRIMARY.example.org."),P)["pass"])

    def test_invalid_source_modes(self):
        q=C+b"peer peer.example.org\nrefclock SHM 0\n"
        self.assertEqual(self.findings(q),["source_mode_not_approved","source_mode_not_approved"])

    def test_unknown_includes(self):
        self.assertEqual(self.findings(C+b"sourcedir /var/run/chrony\ninclude local.conf\nconfdir /etc/chrony.d\n"),
                         ["external_configuration_not_reviewed"]*3)

    def test_unapproved_and_redacted(self):
        q=C.replace(b"time-primary.example.org",b"hidden.example.org")
        r=audit(q,P)
        self.assertEqual([x["code"] for x in r["findings"]],["source_not_approved","approved_source_minimum_not_met"])
        self.assertNotIn("hidden.example.org",json.dumps(r))

    def test_not_nts_or_disabled(self):
        q=C.replace(b"iburst nts\n",b"iburst noselect\n").replace(b"nts maxsources",b"maxsources")
        self.assertEqual(self.findings(q),["source_disabled_for_selection","nts_not_declared","approved_source_minimum_not_met"])

    def test_client_only(self):
        self.assertEqual(self.findings(C.replace(b"port 0",b"port 123\nallow 192.0.2.0/24")),
                         ["serving_allow_present","port_zero_not_declared"])

    def test_duplicate_source(self):
        q=C+b"server TIME-PRIMARY.example.org. nts\n"
        self.assertEqual(self.findings(q),["duplicate_source"])
        self.assertEqual(audit(q,P)["qualifying_sources"],2)

    def test_bad_tracked_syntax(self):
        for q in (C+b"port 1\n",C.replace(b"maxsources 3",b"maxsources"),C.replace(b"maxsources 3",b"invalid"),C+b'server "broken\n'):
            with self.subTest(q=q), self.assertRaises(ValueError):
                audit(q,P)

    def test_bad_policy(self):
        for p in (P.replace(b"true",b"2"),P.replace(b'"minimum_sources":2',b'"minimum_sources":3'),
                  P.replace(b"server",b"peer"),P.replace(b'"client_only":true',b'"client_only":true,"client_only":true')):
            with self.subTest(p=p),self.assertRaises(ValueError):
                policy(p)

    def test_actual_cli(self):
        cmd=[sys.executable,"tool.py"]
        x=subprocess.run(cmd+["example.conf","policy.json"],capture_output=True,text=True,check=True)
        self.assertIn(CREDIT,x.stderr)
        self.assertTrue(json.loads(x.stdout)["pass"])
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"test.conf";p.write_bytes(C.replace(b"port 0",b"port 123"))
            self.assertEqual(subprocess.run(cmd+[str(p),"policy.json"],capture_output=True).returncode,1)
            p.write_bytes(C+b"port 1\n")
            failed=subprocess.run(cmd+[str(p),"policy.json"],capture_output=True)
            self.assertEqual((failed.returncode,failed.stdout),(2,b""))
