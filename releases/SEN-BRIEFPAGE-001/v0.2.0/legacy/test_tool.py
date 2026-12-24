# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from html.parser import HTMLParser

ROOT=Path(__file__).resolve().parent
class Tags(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags=[]
    def handle_starttag(self,tag,attrs):
        self.tags.append((tag,dict(attrs)))

class CLI(unittest.TestCase):
    def setUp(self):
        self.data=json.loads((ROOT/"example.json").read_text())
    def cli(self,flag=None,code=0,raw=None):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory)/"packet.json"
            p.write_bytes(raw if raw is not None else json.dumps(self.data).encode())
            run=subprocess.run([sys.executable,str(ROOT/"tool.py"),str(p)]+([flag] if flag else []),capture_output=True,timeout=10)
        self.assertEqual(run.returncode,code,run.stderr)
        self.assertIn(b"Adam Joseph Rivers",run.stderr)
        self.assertNotIn(b"Traceback",run.stderr)
        if code==2:
            self.assertEqual(run.stdout,b"")
        return run.stdout.decode()
    def test_distinguishes_missing_from_explicit_na(self):
        text=self.cli()
        self.assertIn('<th scope="row">Total</th><td>1</td><td>1</td><td>1</td><td>1</td>',text)
        self.assertIn('<td>Unassessed</td><td>None recorded</td>',text)
    def test_summary_omits_details(self):
        s=self.cli("--summary-only")
        for fragment in ("<code>c1","Run a restore drill","record-a","<h2>Check details"):
            self.assertNotIn(fragment,s)
        self.assertIn("Outcome count per assessment area",s)
    def test_html_text_escaped(self):
        self.data["title"]='<img src="https://example.test">'
        self.data["checks"][0].update(area="A&Z",label="<b>Drill</b>")
        s=self.cli()
        self.assertIn("&lt;img",s)
        self.assertIn("A&amp;Z",s)
        self.assertIn("&lt;b&gt;Drill&lt;/b&gt;",s)
        self.assertNotIn("<img",s)
    def test_static_markup_and_accessible_headers(self):
        p=Tags()
        p.feed(self.cli())
        self.assertIn(("th",{"scope":"col"}),p.tags)
        self.assertIn(("th",{"scope":"row"}),p.tags)
        self.assertIn(("caption",{}),p.tags)
        self.assertFalse(any(tag in ("script","iframe","link","form") or set(attrs)&{"src","href"} for tag,attrs in p.tags))
    def test_exact_bytes_deterministic(self):
        self.assertEqual(self.cli(),self.cli())
    def test_unrelated_and_duplicate_outcomes_rejected(self):
        e=self.data["outcomes"][0]
        self.data["outcomes"].append(e)
        self.cli(code=2)
        self.data["outcomes"].pop()
        e["check"]="unknown"
        self.cli(code=2)
    def test_unrecognized_state_and_additional_fields(self):
        e=self.data["outcomes"][0]
        e["state"]="unassessed"
        self.cli(code=2)
        e["state"]="pass"
        e["description"]="private"
        self.cli(code=2)
    def test_duplicate_checks_and_keys(self):
        self.data["checks"].append(self.data["checks"][0])
        self.cli(code=2)
        self.cli(code=2,raw=b'{"schema":1,"schema":1}')
    def test_control_and_bidi_rejected(self):
        for value in ("Title\u202eNo","Title\nRow"):
            self.data["title"]=value
            self.cli(code=2)
    def test_zero_outcomes_not_zero_coverage(self):
        self.data["outcomes"]=[]
        self.assertIn('<th scope="row">Total</th><td>0</td><td>0</td><td>0</td><td>4</td>',self.cli())
    def test_five_thousand_checks(self):
        self.data["checks"]=[{"id":"c"+str(i),"area":"Recovery","label":"Prepare report"} for i in range(5000)]
        self.data["outcomes"]=[]
        self.assertIn("<td>5000</td>",self.cli("--summary-only"))
    def test_packet_byte_limit(self):
        self.cli(code=2,raw=b" "*((2*1024*1024)+1))
