import csv
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import unittest
from tool import CREDIT, diff, read, timeline

DATA=Path("example.json").read_bytes()


class Tests(unittest.TestCase):
    def test_as_of_not_after_observation(self):
        d=diff(read(DATA),"2026-09-18","2026-10-10")
        self.assertEqual((d["before_observed_on"],d["after_observed_on"]),("2026-09-01","2026-10-05"))
        self.assertEqual([x["kind"] for x in d["changes"]],["not_in_later_snapshot","newly_observed","record_changed"])

    def test_absence_not_repeal(self):
        d=timeline(read(DATA),"2026-12-01","archive")
        self.assertEqual(d["observations"][0]["record"]["status"],"adopted")
        self.assertIsNone(d["observations"][1]["record"])

    def test_backdated_effective_does_not_override_observation(self):
        d=timeline(read(DATA),"2026-10-02","transparency")
        self.assertEqual(len(d["observations"]),1)
        self.assertEqual(d["observations"][0]["record"]["version"],"R1")

    def test_evidence_only_update(self):
        d=json.loads(DATA)
        rows=d["snapshots"]
        rows[1]["entries"]=json.loads(json.dumps(rows[0]["entries"]))
        rows[1]["entries"][0]["sources"][0]["retrieved_on"]="2026-10-04"
        r=diff(read(json.dumps(d).encode()),"2026-09-01","2026-10-05")
        self.assertEqual([x["kind"] for x in r["changes"]],["evidence_changed"])

    def test_duplicate_records_and_json_keys(self):
        d=json.loads(DATA)
        d["snapshots"][0]["entries"]*=2
        with self.assertRaisesRegex(ValueError,"Duplicate policy"):
            read(json.dumps(d).encode())
        with self.assertRaisesRegex(ValueError,"Duplicate JSON"):
            read(b'{"schema": "v1", "schema": "v2"}')

    def test_invalid_date_and_order(self):
        for pair in (("2026-08-01","2026-10-05"),("2026-10-06","2026-10-05"),("2026-02-30","2026-10-05")):
            with self.subTest(pair=pair),self.assertRaises(ValueError):
                diff(read(DATA),*pair)

    def test_insufficient_snapshot_order(self):
        d=json.loads(DATA);d["snapshots"].reverse()
        with self.assertRaisesRegex(ValueError,"increasing"):
            read(json.dumps(d).encode())

    def test_future_evidence(self):
        with self.assertRaisesRegex(ValueError,"retrieval"):
            read(DATA.replace(b"2026-08-30",b"2026-12-30"))

    def test_invalid_source_urls(self):
        for url in (b"file:///x",b"https://user@x.org/",b"https://example.org/?token=x",
                    b"https://x.org:8443/x",b"https://x.org/x#fragment"):
            with self.subTest(url=url),self.assertRaisesRegex(ValueError,"URL"):
                read(DATA.replace(b"https://example.org/public/transparency",url))

    def test_cli_csv(self):
        p=subprocess.run([sys.executable,"tool.py","example.json","diff","--from","2026-09-18","--to","2026-10-11","--format","csv"], text=True,capture_output=True)
        self.assertEqual(p.returncode,0)
        self.assertIn(CREDIT,p.stderr)
        result=list(csv.DictReader(io.StringIO(p.stdout)))
        self.assertEqual(len(result),3)
        self.assertEqual(result[0]["input_sha256"],hashlib.sha256(DATA).hexdigest())

    def test_cli_timeline_and_failure(self):
        cmd=[sys.executable,"tool.py","example.json","timeline","archive","--through"]
        result=json.loads(subprocess.check_output(cmd+["2026-10-05"]))
        self.assertIsNone(result["observations"][-1]["record"])
        p=subprocess.run(cmd+["2026-08-01"],capture_output=True)
        self.assertEqual((p.returncode,p.stdout),(2,b""))
