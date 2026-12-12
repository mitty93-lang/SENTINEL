import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from corpus_audit import REQUIRED, audit, MITRE_COPYRIGHT


def jline(value):
    return (json.dumps(value, separators=(",", ":")) + "\n").encode()


def make_archive(path: Path, edge=None):
    technique = {"id": "T1000", "stix_id": "attack-pattern--1", "name": "Example"}
    software = {"stix_id": "tool--1", "name": "Example tool"}
    segment = {"id": "example", "name": "Example", "demand": {"rate": 0.5, "count": 100}}
    crosswalk = {"segment": "example", "techniques": ["T1000", "T9999"], "software_count": 1,
                 "software": [{"stix_id": "tool--1"}]}
    model = {"segments": ["example"], "probabilities": {"example": {"T1000": -1.0}}}
    digest = {"segment": "example"}
    edge = edge or {"software": "tool--1", "technique": "attack-pattern--1"}
    data = {
        REQUIRED[0]: jline(technique),
        REQUIRED[1]: jline(software),
        REQUIRED[2]: jline(edge),
        REQUIRED[3]: json.dumps([segment]).encode(),
        REQUIRED[4]: json.dumps([crosswalk]).encode(),
        REQUIRED[5]: json.dumps(model).encode(),
        REQUIRED[6]: json.dumps([digest]).encode(),
    }
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name, raw in data.items():
            zf.writestr(name, raw)


class CorpusAuditTests(unittest.TestCase):
    def test_reports_unmapped_ids_and_refuses_gap_score(self):
        with tempfile.TemporaryDirectory() as d:
            archive = Path(d) / "input.zip"
            make_archive(archive)
            report = audit(archive)
            self.assertEqual(report["summary"]["technique_records"], 1)
            self.assertEqual(report["summary"]["valid_relationships"], 1)
            self.assertEqual(report["segment_results"][0]["technique_ids_not_found"], ["T9999"])
            self.assertEqual(report["segment_results"][0]["software_links_from_supplied_edges"], 1)
            self.assertIsNone(report["market_gap_score"])
            self.assertIn("example", report["summary"]["demand_segments_with_mixed_numeric_scales"])
            self.assertFalse(report["summary"]["training_provenance_present"])
            self.assertEqual(report["third_party_notice"]["copyright_designation"], MITRE_COPYRIGHT)
            self.assertIn("research, development, and commercial purposes", report["third_party_notice"]["license_text"])

    def test_invalid_relationship_is_reported(self):
        with tempfile.TemporaryDirectory() as d:
            archive = Path(d) / "input.zip"
            make_archive(archive, {"software": "missing-tool", "technique": "missing-technique"})
            report = audit(archive)
            self.assertEqual(report["summary"]["invalid_relationships"], 1)
            self.assertEqual(report["data_integrity"]["invalid_relationship_examples"],
                             [{"software": "missing-tool", "technique": "missing-technique"}])

    def test_missing_required_member_fails(self):
        with tempfile.TemporaryDirectory() as d:
            archive = Path(d) / "input.zip"
            with zipfile.ZipFile(archive, "w") as zf:
                zf.writestr("unrelated.txt", "x")
            with self.assertRaisesRegex(ValueError, "required member missing"):
                audit(archive)

    def test_invalid_zip_fails(self):
        with tempfile.TemporaryDirectory() as d:
            archive = Path(d) / "bad.zip"
            archive.write_bytes(b"not a zip")
            with self.assertRaisesRegex(ValueError, "invalid ZIP archive"):
                audit(archive)


if __name__ == "__main__":
    unittest.main()
