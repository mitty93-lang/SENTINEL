# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
# SENTINEL | Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC
import hashlib
import json
import subprocess
import sys
import unittest
from pathlib import Path
from tool import combine

BASE=Path(__file__).parent
A=(BASE/"source-a.sarif").read_bytes()
B=(BASE/"source-b.sarif").read_bytes()


def change(raw,fn):
    x=json.loads(raw)
    fn(x["runs"][0])
    return json.dumps(x).encode()


class TestMerger(unittest.TestCase):
    def test_shared_finding_conflict_and_provenance(self):
        r=combine([A,B])
        self.assertEqual((r["imported_results"],r["finding_groups"]),(3,2))
        shared=next(x for x in r["findings"] if x["rule"]=="style.blank")
        self.assertTrue(shared["severity_conflict"])
        self.assertEqual({x["level"] for x in shared["observations"]},{"note","warning"})
        self.assertEqual({x["source_sha256"] for x in shared["observations"]},
                         {hashlib.sha256(x).hexdigest() for x in (A,B)})

    def test_rule_default_resolves_without_index(self):
        def change_result(run):
            first=run["results"][0]
            del first["ruleIndex"]
            first["ruleId"]="style.blank"
        a=change(A,change_result)
        shared=next(r for r in combine([a,B])["findings"] if r["rule"]=="style.blank")
        self.assertEqual({r["level"] for r in shared["observations"]},{"note","warning"})

    def test_order_invariant(self):
        self.assertEqual(combine([A,B]),combine([B,A]))

    def test_duplicate_document_is_counted_once(self):
        self.assertEqual(combine([A,B,A]),combine([A,B]))

    def test_different_tools_do_not_merge(self):
        c=change(B,lambda r:r["tool"]["driver"].update(name="other-tool"))
        self.assertEqual(combine([A,c])["finding_groups"],3)

    def test_different_regions_do_not_merge(self):
        c=change(B,lambda r:r["results"][0]["locations"][0]["physicalLocation"]["region"].update(startLine=9))
        self.assertEqual(combine([A,c])["finding_groups"],3)

    def test_absolute_and_parent_paths_are_not_published(self):
        for uri in ("file:///private/note.md","../note.md","public/%2e%2e/private.md","https://example.org/private.md"):
            with self.subTest(uri=uri):
                c=change(B,lambda r:r["results"][0]["locations"][0]["physicalLocation"]["artifactLocation"].update(uri=uri))
                view=combine([A,c])
                self.assertEqual(view["finding_groups"],3)
                self.assertNotIn(uri,json.dumps(view))

    def test_bad_artifact_index(self):
        c=change(A,lambda r:r["results"][0]["locations"][0]["physicalLocation"]["artifactLocation"].update(index=9))
        with self.assertRaisesRegex(ValueError,"index"):combine([c])

    def test_missing_locations_not_combined(self):
        a=change(A,lambda r:r["results"][0].update(locations=[]))
        b=change(B,lambda r:r["results"][0].update(locations=[]))
        self.assertEqual(combine([a,b])["finding_groups"],3)

    def test_duplicate_keys_rejected(self):
        with self.assertRaisesRegex(ValueError,"duplicate"):
            combine([b'{"version":"2.1.0","version":"2.1.0","runs":[]}'])

    def test_cli_runs_without_disclosing_message(self):
        r=subprocess.run([sys.executable,str(BASE/"tool.py"),str(BASE/"source-a.sarif"),
                          str(BASE/"source-b.sarif")],text=True,capture_output=True,check=True)
        self.assertEqual(json.loads(r.stdout),combine([A,B]))
        self.assertNotIn("blank line",r.stdout)
        self.assertIn("Adam Joseph Rivers",r.stderr)
