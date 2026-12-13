import unittest
import csv
import io
import json
from contextlib import redirect_stdout, redirect_stderr
from unittest.mock import patch
from tool import ATTR, report, stamp, to_csv, main

AT = stamp("2026-12-13T14:00:00Z")
RAW = b"""id,channel,received_at,triaged_at
A,portal,2026-12-13T13:00:00Z,2026-12-13T13:15:00Z
B,portal,2026-12-13T13:00:00Z,2026-12-13T13:40:00Z
C,portal,2026-12-13T13:10:00Z,
D,phone,2026-12-13T13:55:00Z,
E,phone,2026-12-13T13:30:00Z,2026-12-13T13:30:00Z
"""

class Tests(unittest.TestCase):
    def test_totals(self):
        got=report(RAW,AT,1800,1)["totals"]
        self.assertEqual((got["reports"],got["open"],got["triaged"]),(5,2,3))
        self.assertEqual((got["triaged_within_sla"],got["triaged_over_sla"]),(2,1))
        self.assertEqual((got["open_over_sla"],got["open_within_sla_window"]),(1,1))
        self.assertEqual((got["sla_known_outcomes"],got["sla_attainment_percent"]),(4,50))
        self.assertEqual((got["median_triage_seconds"],got["p90_triage_seconds"],got["oldest_open_seconds"]),(900,2400,3000))

    def test_boundary(self):
        r=report(RAW.replace(b"13:40:00Z",b"13:30:00Z").replace(b"13:10:00Z",b"13:30:00Z"),AT,1800,1)["totals"]
        self.assertEqual((r["open_over_sla"],r["triaged_within_sla"]),(0,3))

    def test_offset(self):
        new=RAW.replace(b"13:00:00Z",b"08:00:00-05:00")
        self.assertEqual(report(new,AT,1800,1)["totals"],report(RAW,AT,1800,1)["totals"])

    def test_omit_small_channel_preserve_totals(self):
        r=report(RAW,AT,1800,3)
        self.assertEqual(list(r["channels"]),["portal"])
        self.assertEqual(r["omitted_channel_count"],1)
        self.assertEqual(r["totals"]["reports"],5)

    def test_duplicate(self):
        with self.assertRaisesRegex(ValueError,"duplicate report"):
            report(RAW.replace(b"D,phone",b"A,phone"),AT,1800,1)

    def test_wrong_header(self):
        with self.assertRaisesRegex(ValueError,"expected header"):
            report(RAW.replace(b"id,channel",b"contact,channel"),AT,1800,1)

    def test_reject_formulas(self):
        with self.assertRaisesRegex(ValueError,"opaque"):
            report(RAW.replace(b",phone,",b",=formula,"),AT,1800,1)

    def test_reject_reversed_and_future(self):
        for raw in (RAW.replace(b"13:40:00Z",b"12:40:00Z"), RAW.replace(b"13:40:00Z",b"15:40:00Z")):
            with self.assertRaisesRegex(ValueError,"timestamps"):
                report(raw,AT,1800,1)

    def test_one_open_healthy_null_denominator(self):
        raw=RAW.splitlines()[0]+b"\n"+RAW.splitlines()[4]+b"\n"
        r=report(raw,AT,1800,1)
        self.assertIsNone(r["totals"]["sla_attainment_percent"])
        self.assertIsNone(r["totals"]["median_triage_seconds"])

    def test_csv_fields(self):
        raw=to_csv(report(RAW,AT,1800,1))
        rows=list(csv.DictReader(io.StringIO(raw)))
        self.assertEqual([r["channel"] for r in rows],["","phone","portal"])
        self.assertTrue(all(len(r["input_sha256"])==64 for r in rows))

    def test_entrypoint(self):
        out=io.StringIO()
        err=io.StringIO()
        with patch("pathlib.Path.open", return_value=io.BytesIO(RAW)), redirect_stdout(out), redirect_stderr(err):
            self.assertEqual(main(["fixture.csv","--as-of","2026-12-13T14:00:00Z","--sla-seconds","1800"]),0)
        self.assertEqual(json.loads(out.getvalue())["totals"]["reports"],5)
        self.assertIn(ATTR,err.getvalue())

    def test_bulk_counts(self):
        raw=RAW.splitlines()[0]+b"\n"+b"".join(("R-%d,portal,2026-12-13T13:55:00Z,\n"%i).encode() for i in range(10000))
        self.assertEqual(report(raw,AT,1800,1)["totals"]["open"],10000)
