import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import unittest

import tool

DIR=Path(__file__).parent
RAW=(DIR/"example-effective.txt").read_bytes()
POLICY=(DIR/"approved.json").read_bytes()
A=b"chacha20-poly1305@openssh.com"
B=b"aes256-gcm@openssh.com"


class Trials(unittest.TestCase):
    def test_approved(self):
        out=tool.assess(RAW,POLICY)
        self.assertTrue(out["pass"])
        self.assertEqual(out["effective_sha256"],hashlib.sha256(RAW).hexdigest())

    def test_missing_family(self):
        out=tool.assess(RAW.splitlines()[0],POLICY)
        self.assertIn("missing_family",[x["code"] for x in out["findings"]])

    def test_altered_first_choice(self):
        out=tool.assess(RAW.replace(A+b","+B,B+b","+A),POLICY,RAW)
        self.assertIn("first_choice_not_preferred",[x["code"] for x in out["findings"]])
        self.assertTrue(out["changes"][0]["preference_order_changed"])

    def test_extra_and_required(self):
        raw=RAW.replace(B,b"aes128-gcm@openssh.com")
        codes={r["code"] for r in tool.assess(raw,POLICY)["findings"]}
        self.assertEqual(codes,{"not_allowed","required_candidate_missing"})

    def test_add_and_remove(self):
        new=RAW.replace(B,b"aes128-gcm@openssh.com")
        changed=tool.assess(new,POLICY,RAW)["changes"][0]
        self.assertEqual(changed["added"],["aes128-gcm@openssh.com"])
        self.assertEqual(changed["removed"],[B.decode()])
        self.assertFalse(changed["preference_order_changed"])

    def test_redaction(self):
        out=tool.assess(RAW+b"identityfile /private/key\nhost sentinel.invalid\n",POLICY)
        self.assertNotIn("/private/key",json.dumps(out))
        self.assertNotIn("sentinel.invalid",json.dumps(out))

    def test_duplicates_and_raw_config(self):
        for raw in (RAW+RAW, b"Host *\nHostName name\n",b"Ciphers +mycipher\n",b"macs a,,b\n"):
            with self.subTest(raw=raw),self.assertRaises(ValueError):
                tool.ssh_config(raw)

    def test_reject_bad_policy(self):
        for doc in (b'{"profile":"x","profile":"y","families":{}}',
                    b'{"profile":"x","families":{"ciphers":{"allow":["a"],"require_any":["b"]}}}',
                    b'{"profile":"x","families":{"ciphers":{"allow":["a*"]}}}'):
            with self.subTest(doc=doc),self.assertRaises(ValueError):
                tool.policy(doc)

    def test_cli_pass_and_stable_report(self):
        out=subprocess.check_output([sys.executable,"tool.py","example-effective.txt","approved.json"])
        self.assertEqual(json.loads(out),json.loads((DIR/"example-report.json").read_bytes()))

    def test_cli_failure_status(self):
        r=subprocess.run([sys.executable,"tool.py","example.config","approved.json"],capture_output=True)
        self.assertEqual(r.returncode,0,r.stderr)  # standalone fixture has the same literal settings
        r=subprocess.run([sys.executable,"tool.py","approved.json","approved.json"],capture_output=True)
        self.assertEqual(r.returncode,2)

    @unittest.skipUnless(shutil.which("ssh"),"OpenSSH is not installed")
    def test_real_openssh_effective_config(self):
        out=subprocess.check_output(["ssh","-G","-F",str(DIR/"example.config"),"sentinel.invalid"],stderr=subprocess.DEVNULL)
        snapshot=tool.ssh_config(out)
        self.assertGreaterEqual(len(snapshot),4)
        self.assertTrue(tool.assess(out,POLICY)["pass"])
