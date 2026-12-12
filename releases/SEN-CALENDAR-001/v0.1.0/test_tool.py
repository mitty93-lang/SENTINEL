# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import copy
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
import tool

ROOT=Path(__file__).parent
EX=ROOT/"example-milestones.json"


class CalendarTests(unittest.TestCase):
    def setUp(self):
        self.data=tool.read(EX)

    def render(self):
        return tool.render(self.data)

    def events(self):
        stream=re.sub(rb"\r\n ",b"",self.render())
        return [dict(line.split(b":",1) for line in e.split(b"\r\n") if b":" in line)
                for e in stream.split(b"BEGIN:VEVENT\r\n")[1:]]

    def test_import_fields_and_dates(self):
        rows=self.events()
        self.assertEqual([r[b"DTSTART;VALUE=DATE"] for r in rows],[b"20261210",b"20261216",b"20261218"])
        self.assertEqual(len(set(r[b"UID"] for r in rows)),3)
        self.assertTrue(all(r[b"CLASS"]==b"PRIVATE" and r[b"TRANSP"]==b"TRANSPARENT" for r in rows))
        self.assertNotIn(b"ATTENDEE",self.render())

    def test_change_keeps_uid(self):
        old=self.events()[-1]
        self.data["milestones"][0].update(date="2026-12-20",sequence=2,updated_at="2026-12-13T00:00:00Z")
        current=self.events()[-1]
        self.assertEqual(current[b"UID"],old[b"UID"])
        self.assertNotEqual(current[b"DTSTART;VALUE=DATE"],old[b"DTSTART;VALUE=DATE"])
        self.assertEqual(current[b"DTSTAMP"],b"20261213T000000Z")
        self.assertEqual(current[b"SEQUENCE"],b"2")

    def test_namespace_separates_exports(self):
        old=self.events()[0][b"UID"]
        self.data["calendar_id"]="other-queue"
        self.assertNotEqual(self.events()[0][b"UID"],old)

    def test_folding_and_line_endings(self):
        self.data["milestones"][0]["case_id"]="X"*80
        ics=self.render()
        self.assertNotIn(b"\n",ics.replace(b"\r\n",b""))
        self.assertTrue(all(len(s)<=75 for s in ics.split(b"\r\n")))
        self.assertTrue(self.events()[-1][b"SUMMARY"].endswith(b"("+b"X"*80+b")"))

    def test_order_determinism(self):
        before=self.render()
        self.data["milestones"].reverse()
        self.assertEqual(before,self.render())

    def test_duplicate_pair(self):
        self.data["milestones"].append(copy.deepcopy(self.data["milestones"][0]))
        with self.assertRaisesRegex(ValueError,"duplicate case"):
            self.render()

    def test_date_zone_and_int(self):
        for k,v in [("date","2026-02-29"),("updated_at","2026-12-12T01:00:00+00:00"),("sequence",True)]:
            before=self.data["milestones"][0][k]
            self.data["milestones"][0][k]=v
            with self.assertRaises(ValueError):self.render()
            self.data["milestones"][0][k]=before

    def test_external_data_and_property_injection(self):
        self.data["milestones"][0]["note"]="not part of the schema"
        with self.assertRaisesRegex(ValueError,"unexpected"):self.render()
        del self.data["milestones"][0]["note"]
        self.data["milestones"][0]["case_id"]="x\r\nATTENDEE:y"
        with self.assertRaisesRegex(ValueError,"opaque"):self.render()

    def test_cli_partial_output_rejected(self):
        call=[sys.executable,str(ROOT/"tool.py")]
        r=subprocess.run(call+[str(EX)],capture_output=True,check=True)
        self.assertIn(b"Adam Joseph Rivers",r.stderr)
        self.assertTrue(r.stdout.endswith(b"END:VCALENDAR\r\n"))
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"bad.json"; p.write_text('{"schema":1,"schema":2}')
            bad=subprocess.run(call+[str(p)],capture_output=True)
            self.assertEqual((bad.returncode,bad.stdout),(2,b""))

    def test_reject_empty_calendar(self):
        self.data["milestones"]=[]
        with self.assertRaisesRegex(ValueError,"1 to"):
            self.render()
