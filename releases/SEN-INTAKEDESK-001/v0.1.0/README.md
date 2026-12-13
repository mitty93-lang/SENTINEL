# IntakeDesk Report Intake 0.1.0

IntakeDesk gives a coordinated disclosure intake team a local snapshot of acknowledgement deadlines and queue routing. Provide redacted report IDs, dates and channel/team labels. The report separates unmapped channels, unassigned or misrouted cases, cases still within the response period, overdue acknowledgements and acknowledgements sent late. It does not read report text, contact a reporter or system, or change queue records.

```sh
python -B tool.py example.json > intake-review.json
python -B -m unittest discover -v
```

Python 3.10+ standard library. Exit 0 means the snapshot contains no routing or acknowledgement issues, 1 means one or more visible cases require review, and 2 means invalid input. Zero visible cases are represented by reviewed: 0, with separate future receipt counts.

Input JSON up to 8 MiB contains schema (integer 1), as_of (ISO calendar date), channels and cases. Channels (1–512 entries) have id, team and acknowledgement_days (integer 0–365). Cases (1–20,000 entries) have id, channel, received, acknowledged (date or null), and team (label or null). Dates use YYYY-MM-DD. Labels are 1–64 lowercase letters, digits, hyphens or underscores and start with a letter or digit. Duplicate IDs or JSON fields and acknowledgements predating receipt fail validation.

The due date is the receipt date plus the configured number of calendar days. An acknowledgement on the due date is on time, and an open case becomes overdue the next day. Receipts after the snapshot date are counted but excluded. An acknowledgement after that date is not used to grade historical state. This policy uses supplied calendar dates, not business hours, holidays or message delivery records.

Catalogue: SEN-CY-21-01 Report intake. Created by Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. License: LicenseRef-NULLIFY-Attribution-1.0.
