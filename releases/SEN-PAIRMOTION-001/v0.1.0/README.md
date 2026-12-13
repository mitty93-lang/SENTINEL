# PairMotion Coverage Comparison 0.1.0

PairMotion compares two saved defensive assessment snapshots on matched control, scope and assessment method. It shows genuine comparable coverage gains and losses separately from new scope, removed scope, missing assessments, and stale evidence. This avoids counting additions or exclusions as enhancements in an existing assessment.

```sh
python -B tool.py example.json > coverage-comparison.json
python -B -m unittest discover -v
```

Python 3.10+ standard library. Exit 0 means the report has comparable evidence pairs, 1 means none are available, and 2 means invalid input. Losses are reported but are not process errors. No network, asset access, or external data reads.

Input JSON up to 8 MiB consists of schema (integer 1), max_evidence_days (0–3660 inclusive), before and after. Each snapshot has on (ISO date) and 1–20,000 controls. A control row has lowercase labels id, scope and method (1–64 letters, digits, underscores and hyphens, starting with a letter or digit), status (covered, not-covered or unassessed), observed (ISO date or null) and evidence (label or null). Assessed rows require both evidence fields; unassessed rows require both null. Scope or method changes produce a distinct key and cannot silently enter the paired denominator. Coverage change is the exact rational difference in paired coverage proportions; null if there are no pairs.

The tool measures declared evidence coverage, not control effectiveness. It computes freshness separately at each snapshot date and does not read evidence content.

Catalogue: SEN-CY-20-02 Coverage comparison. Created by Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. License: LicenseRef-NULLIFY-Attribution-1.0.
