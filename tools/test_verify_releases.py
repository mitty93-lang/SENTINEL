# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
# Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from verify_releases import verify,verify_zip

ROOT=Path(__file__).resolve().parents[1]
CFG=json.loads((ROOT/"project/config.json").read_text())
CAT=json.loads((ROOT/CFG["catalogue"]).read_text())
ENTRY=next(e for e in CAT["entries"] if e["id"]=="SEN-FUZZ-001")


class Tests(unittest.TestCase):
    def test_verified_archive_and_pinning(self):
        n,immutable=verify_zip(ROOT,ENTRY)
        self.assertGreater(n,0)
        self.assertTrue(immutable)

    def test_mutable_catalogue_ref_rejected(self):
        row=ENTRY.copy()
        for key in ("source_url","public_url","package_url"):
            if key in row:
                segments=row[key].split("/")
                segments[6]="main"
                row[key]="/".join(segments)
        with self.assertRaisesRegex(ValueError,"immutable release commit"):
            verify_zip(ROOT,row)

    def test_public_docs_reject_catalogue_link_drift(self):
        import verify_releases as checker
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            link=ENTRY["package_url"]
            (root/"README.md").write_text(f"[ZIP]({link})\n",encoding="utf-8")
            self.assertEqual(checker.verify_discovery_links(root,{"README.md"}, {link}),1)
            (root/"README.md").write_text(f"[ZIP]({link.replace(link.split('/')[6],'0'*40)})\n",encoding="utf-8")
            with self.assertRaisesRegex(ValueError,"does not match catalogue"):
                checker.verify_discovery_links(root,{"README.md"},{link})

    def test_invalid_hash_rejected(self):
        with self.assertRaisesRegex(ValueError,"ZIP digest mismatch"):
            verify_zip(ROOT,{**ENTRY,"package_sha256":"0"*64})

    def test_unrelated_archive_url_rejected(self):
        with self.assertRaisesRegex(ValueError,"canonical SENTINEL artifact"):
            verify_zip(ROOT,{**ENTRY,"package_url":ENTRY["package_url"].replace("mitty93-lang/SENTINEL","elsewhere/repo")})

    def test_copied_source_drift_detected(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            root_releases=root/"releases/SEN-FUZZ-001"
            shutil.copytree(ROOT/"releases/SEN-FUZZ-001",root_releases)
            p=root_releases/"v0.1.0/README.md"
            p.write_bytes(p.read_bytes()+b"\nchanged\n")
            with self.assertRaisesRegex(ValueError,"source checksum mismatch"):
                verify_zip(root,ENTRY)

    def test_cli_current_catalogue(self):
        c=subprocess.run([sys.executable,str(ROOT/"tools/verify_releases.py")],text=True,capture_output=True,check=True)
        r=json.loads(c.stdout)
        self.assertEqual(r,verify(ROOT))
        self.assertEqual(r["verified_zips"],len([e for e in CAT["entries"] if e.get("state")=="published_verified"]))
        self.assertIn("Adam Joseph Rivers",c.stderr)

class StudioRegression(unittest.TestCase):
    def test_distinct_editions_and_raw_pin(self):
        editions=[e for e in CAT["entries"] if e["id"]=="SEN-KIT-001"]
        self.assertTrue({"0.1.0","0.2.0"} <= {e["version"] for e in editions})
        for entry in editions:
            self.assertTrue(verify_zip(ROOT,entry)[1])
        current=next(e for e in editions if e["version"]=="0.2.0")
        for wrong in ("main","a"*40):
            url=current["package_url"].replace(current["artifact_commit"],wrong)
            with self.assertRaises(ValueError):
                verify_zip(ROOT,{**current,"package_url":url})
