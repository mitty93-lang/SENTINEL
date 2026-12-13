# SurfaceRoster Service Ownership 0.1.0

SurfaceRoster helps defensive service owners maintain a reviewable roster from an existing redacted inventory. It checks that active services have a current owner attestation and retired services have a recorded retirement confirmation dated on or after retirement. Same-day conflicting attestations remain visible instead of winning by input order. It does not discover assets, accept endpoints, contact services, inspect configurations or make service changes.

```sh
python -B tool.py example.json > roster-review.json
python -B -m unittest discover -v
```

Python 3.10+ standard library. Exit 0 means no visible records need review, exit 1 means at least one record needs review, and exit 2 means invalid input. The report records the input digest and IDs of the latest eligible owner attestations.

Input JSON up to 8 MiB contains integer schema 1, ISO snapshot date on, refresh_days (0–3660), 1–20,000 inventory records and up to 20,000 attestations. Each inventory record has id, owner, registered date and retired date or null. Each attestation has id, service_id, reviewer label, date, and disposition of active or retired. Labels are up to 64 lowercase letters, digits, hyphens or underscores starting with a letter or digit. Dates use YYYY-MM-DD. IDs are unique within each section. Reviewer labels must equal the registered owner to contribute evidence; this is a consistency check, not authentication. Registrations and attestations after the snapshot are excluded. The ownership table remains unchanged.

Catalogue: SEN-CY-01-04 Attack-surface management. Created by Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. License: LicenseRef-NULLIFY-Attribution-1.0.
