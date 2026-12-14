# EvidencePack 0.1.0

Compile a review handoff by control owner from required documentary evidence and saved acceptance receipts. The report retains the exact selected IDs, missing artifact kinds, stale or conflicting records, and maps blockers to the expected control owner. Provide as_of with ISO calendar dates; each control names id, owner and required artifact labels. Documents name id, control, kind, status (accepted or rejected), reviewed and expires. A later rejection blocks release of an older pass; same-day records are not ordered. No systems, documents, paths, platforms or recipients are contacted.

Run `python tool.py example.json` with Python 3.10+. Supply the saved JSON shape in the example. Exit 0 means no declared coverage issue; 1 means review; 2 means invalid input. The maximum input is 8 MiB. This is an offline administrative report, not a system test. Catalogue SEN-OF-23-01. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
