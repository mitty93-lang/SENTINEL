# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import csv
import hashlib
import json
from pathlib import Path
import plistlib
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile,ZipInfo
from make_example import APP,EXT,example
from tool import CREDIT,inspect,plist
ROOT=Path(__file__).resolve().parent

class OrchardTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=Path(t.name)

    def test_ipa_and_order(self):
        p=self.root/"ok.ipa";example(p)
        r=inspect(p)
        self.assertEqual([x["bundle_id"] for x in r["bundles"]],["org.example.orchard","org.example.orchard.share"])
        self.assertEqual(r["input_sha256"],hashlib.sha256(p.read_bytes()).hexdigest())

    def test_binary_and_xml(self):
        for i,fmt in enumerate((plistlib.FMT_BINARY,plistlib.FMT_XML)):
            p=self.root/f"{i}.plist";p.write_bytes(plistlib.dumps(APP,fmt=fmt))
            r=inspect(p)["bundles"][0]
            self.assertEqual((r["release_version"],r["build_version"],r["minimum_os"]),("1.2.0","12","17.0"))

    def test_selected_fields_only(self):
        p=self.root/"test.plist";p.write_bytes(plistlib.dumps({**APP,"private_value":"not-exported"}))
        r=json.dumps(inspect(p))
        self.assertIn("NSCameraUsageDescription",r)
        self.assertNotIn("Fictional fixture disclosure",r)
        self.assertNotIn("not-exported",r)

    def test_duplicate_plist_key(self):
        p=b'<?xml version="1.0"?><plist version="1.0"><dict><key>k</key><string>a</string><key>k</key><string>b</string></dict></plist>'
        with self.assertRaisesRegex(ValueError,"invalid Info"):plist(p)

    def test_unknown_dtd_and_bad_format(self):
        for b in (b'<!DOCTYPE plist []><plist/>',b'not a plist'):
            with self.subTest(b=b),self.assertRaises(ValueError):plist(b)

    def test_component_ids_are_unique(self):
        p=self.root/"repeat.ipa"
        with ZipFile(p,"w") as z:
            z.writestr("Payload/F.app/Info.plist",plistlib.dumps(APP))
            z.writestr("Payload/F.app/PlugIns/X.appex/Info.plist",plistlib.dumps(APP))
        with self.assertRaisesRegex(ValueError,"duplicate bundle IDs"):inspect(p)

    def test_traversal_members_not_extracted(self):
        p=self.root/"test.ipa"
        with ZipFile(p,"w") as z:
            z.writestr("Payload/F.app/Info.plist",plistlib.dumps(APP))
            z.writestr("../elsewhere",b"not selected")
        self.assertEqual(len(inspect(p)["bundles"]),1)
        self.assertFalse((self.root.parent/"elsewhere").exists())

    def test_symlink_member(self):
        p=self.root/"bad.ipa";zinfo=ZipInfo("Payload/F.app/Info.plist")
        zinfo.create_system=3;zinfo.external_attr=0o120777<<16
        with ZipFile(p,"w") as z:z.writestr(zinfo,"/not-selected")
        with self.assertRaisesRegex(ValueError,"invalid or encrypted"):inspect(p)

    def test_multiple_roots_rejected(self):
        p=self.root/"bad.ipa"
        with ZipFile(p,"w") as z:
            for name in ("one","two"):z.writestr(f"Payload/{name}.app/Info.plist",plistlib.dumps(APP))
        with self.assertRaisesRegex(ValueError,"one top-level"):inspect(p)

    def test_file_cap(self):
        p=self.root/"big.plist"
        with p.open("wb") as f:f.truncate(512*1024+1)
        with self.assertRaisesRegex(ValueError,"size"):inspect(p)

    def test_csv_and_credit(self):
        p=self.root/"=name.ipa";example(p)
        c=[sys.executable,str(ROOT/"tool.py"),str(p),"--format","csv"]
        r=subprocess.run(c,check=True,capture_output=True,text=True)
        self.assertIn(CREDIT,r.stderr)
        rows=list(csv.DictReader(r.stdout.splitlines()))
        self.assertEqual(rows[0]["input_name"],"'=name.ipa")
        self.assertEqual(rows[1]["kind"],"extension")

    def test_invalid_batch_no_partial_output(self):
        p=self.root/"ok.ipa";example(p)
        c=[sys.executable,str(ROOT/"tool.py"),str(p),str(self.root/"missing.ipa")]
        r=subprocess.run(c,capture_output=True)
        self.assertEqual((r.returncode,r.stdout),(2,b""))
