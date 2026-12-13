import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
import tool

SAMPLE=Path("example-hostapd.conf").read_bytes()
PRIMARY=SAMPLE.split(b"bss=")[0]
UP=os.getenv("RADIOPOLICY_UPSTREAM")


class Tests(unittest.TestCase):
    def test_separate_bss(self):
        d=tool.inspect(SAMPLE,"sae-only")
        self.assertTrue(d["bss"][0]["passed"])
        self.assertFalse(d["bss"][1]["passed"])
        self.assertEqual(d["bss"][1]["bss_ordinal"],2)

    def test_transition_explicit(self):
        self.assertEqual(tool.inspect(SAMPLE,"sae-transition"),json.loads(Path("example-result.json").read_text()))

    def test_strict_profile_requires_pmf(self):
        d=tool.inspect(PRIMARY.replace(b"ieee80211w=2",b"ieee80211w=1"),"sae-only")
        self.assertEqual(d["bss"][0]["findings"][0]["code"],"management_frame_protection_required")

    def test_rsn_requires_cipher(self):
        d=tool.inspect(PRIMARY.replace(b"rsn_pairwise=CCMP\n",b""),"sae-only")
        self.assertEqual(d["bss"][0]["findings"][0]["code"],"declare_rsn_ciphers_explicitly")

    def test_wps_and_cipher(self):
        d=tool.inspect(PRIMARY.replace(b"wps_state=0",b"wps_state=2").replace(b"CCMP",b"TKIP"),"sae-only")
        self.assertEqual({f["field"] for f in d["bss"][0]["findings"]},{"rsn_pairwise","wps_state"})

    def test_legacy_wpa(self):
        d=tool.inspect(PRIMARY.replace(b"wpa=2",b"wpa=3"),"sae-only")
        self.assertFalse(d["pass"])

    def test_no_inheritance(self):
        d=tool.inspect(PRIMARY+b"bss=secondary\nssid=unused\n","sae-only")
        self.assertFalse(d["bss"][1]["passed"])

    def test_secret_and_network_names_never_returned(self):
        out=json.dumps(tool.inspect(PRIMARY+b"wpa_passphrase=sample-do-not-print\n","sae-only"))
        for x in ("sample-do-not-print","Example-Office","office-lab"):
            self.assertNotIn(x,out)

    def test_wrong_input_rejected(self):
        for data in [PRIMARY+b"wpa=2\n",PRIMARY+b"include=secret-path\n",
                     PRIMARY.replace(b"wpa=2",b"wpa=bad"),b"\0",b"# removed\n",b"x"*1048577]:
            with self.subTest(n=len(data)),self.assertRaises(ValueError):
                tool.inspect(data,"sae-only")

    def test_cli_pass(self):
        r=subprocess.run([sys.executable,"tool.py","example-hostapd.conf","--profile","sae-transition"],capture_output=True)
        self.assertEqual(r.returncode,0)
        self.assertEqual(json.loads(r.stdout),json.loads(Path("example-result.json").read_bytes()))

    def test_cli_findings_csv(self):
        r=subprocess.run([sys.executable,"tool.py","example-hostapd.conf","--format","csv"],capture_output=True)
        self.assertEqual(r.returncode,1)
        self.assertIn(b"sae-only,2,review,ieee80211w",r.stdout)
        self.assertNotIn(b"Example-Guest",r.stdout)

    @unittest.skipUnless(UP,"set RADIOPOLICY_UPSTREAM to the pinned public config")
    def test_upstream_sample_parse(self):
        result=tool.inspect(Path(UP).read_bytes(),"sae-only")
        self.assertEqual(len(result["bss"]),1)
        self.assertFalse(result["pass"])
        self.assertIn("wpa",{r["field"] for r in result["bss"][0]["findings"]})
