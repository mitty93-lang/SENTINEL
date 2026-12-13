# ChronicleSlate v0.1.0

## About

ChronicleSlate compares local snapshots of public policy research and shows how a cited record changes over time. Research and governance teams can track version, status, evidence and coverage separately. Use it when you need to reconstruct what was documented by a certain date, without confusing a missing record with a withdrawal or an effective date with the day your team learned about it.

**SEN-CY-18-02: Historical policy analysis**  
Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

## Quick start

Use Python 3.10 or newer. Run from the extracted ZIP:

```sh
python tool.py example.json diff --from 2026-09-18 --to 2026-10-10
python tool.py example.json diff --from 2026-09-18 --to 2026-10-10 --format csv
python tool.py example.json timeline transparency --through 2026-10-10
```

The fictional example returns a changed policy record, a newly observed entry and an entry not listed in the later snapshot. It makes no claims about a real jurisdiction.

## Data and interpretation

The JSON input uses `sentinel.policy-snapshots.v1`. Supply one consistently scoped series of 1–100 snapshots, ordered by `observed_on`. Each snapshot contains up to 2,000 rows with stable opaque IDs, display title, jurisdiction, version, declared lifecycle status, effective date or null, bounded summary and 1–10 unique HTTPS evidence citations. Evidence retrieval dates must be on or before the observation date. Supply plain HTTPS source URLs without query strings, fragments or credentials. The tool reads and records citations; it does not fetch them.

The diff uses the latest available observation on or before each requested date. A row absent later is not automatically repealed. Changes limited to source evidence are marked separately. The timeline keeps blank observations and does not fill them with assumed statuses. Effective date and observation date remain independent, and status labels come from the input rather than legal inference. JSON includes before/after records and citations. CSV is a compact index of changed fields, suitable for filtering. Reports include the exact input SHA-256. Invalid inputs produce exit 2 and no report.

Use the included example to create a local dataset. Verify source semantics before making decisions based on a supplied record. This tool organizes evidence, not legal conclusions. Source and reproducible package tests: `python -m unittest -v` and `sha256sum -c SHA256SUMS`.
