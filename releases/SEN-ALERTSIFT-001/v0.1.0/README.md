# AlertSift Evidence Metrics 0.1.0

AlertSift helps detection assurance teams report whether alerts in each review queue were assessed and accompanied by an evidence reference. It converts redacted queue exports into per-queue counts and median and 95th-percentile review times. It does not generate alerts, run rules, inspect alert contents, or connect to a service.

```sh
python -B tool.py example.json > metrics.json
python -B -m unittest discover -v
```

Python 3.10+ standard library. Exit 0 returns a valid report, including empty cohorts when no rows fall in the window; exit 2 rejects invalid input. The tool reads an input JSON file up to 8 MiB and changes no records.

The input object contains integer schema 1, start, end and 1–20,000 records. All timestamps use UTC YYYY-MM-DDThh:mm:ssZ. Each record has id, queue, opened, reviewed (timestamp or null), disposition (confirmed, dismissed or unresolved) and evidence (redacted label or null). ID, queue, and evidence labels are lowercase letters, digits, hyphens or underscores, 1–64 characters, starting with a letter or digit. A record without a review timestamp must be unresolved and have no evidence reference.

The half-open review interval includes start and excludes end. Inclusion is based on opened; a review at or after end is counted separately, not used in review outcomes or percentiles. Percentiles use nearest rank over eligible review lags; with no eligible review the result is null. Presence of an evidence label represents recorded support, not independently verified evidence content or detector accuracy. No rule or customer content is required.

SENTINEL catalogue: SEN-CY-19-04 Detection evidence metrics. Created by Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. License: LicenseRef-NULLIFY-Attribution-1.0.
