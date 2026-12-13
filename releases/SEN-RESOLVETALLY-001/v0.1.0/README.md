# ResolveTally DNS Evidence 0.1.0

ResolveTally helps reliability and defensive assurance teams compare daily DNS outcome totals with approved review thresholds. It accepts de-identified aggregate counts and reports separate observation-weighted infrastructure-failure and name-error rates. A low-volume cohort remains insufficient even when its measured rate is zero.

```sh
python -B tool.py example.json > report.json
python -B -m unittest discover -v
```

Python 3.10+ and the standard library. Exit 0 means every group met both limits and the minimum volume, 1 means at least one group needs review or more evidence, and 2 means invalid input. No queries, packet reads, hostnames, addresses, or network or application changes.

Input is JSON up to 8 MiB. Provide integer schema 1, ISO dates from_date and through_date (inclusive, at most 366 days), policy and 1–20,000 rows. Policy defines min_observations (1 to one billion), max_failure_bps and max_name_error_bps (0–10,000). Each row has day, an abstract lowercase cohort label of 1–64 letters, digits, hyphens or underscores beginning with a letter or digit, and disjoint non-negative integer totals for success, name_error, server_error, refused and timeout. Include a single row per cohort and day. Rows outside the period are counted but excluded. Days without records are not imputed; the report shows days_reported.

Infrastructure failures sum server_error, refused and timeout; name_error is assessed separately. Both rates use the total of all outcome counts as denominator. Limits are inclusive; exact rational basis points are rendered as integers or strings like 40000/101. Zero observed events yields null rates. These are summary rates from supplied records, not proof of resolver health or the cause of a failure.

SENTINEL catalogue: SEN-CY-09-02 Protocol evidence analysis. Created by Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. License: LicenseRef-NULLIFY-Attribution-1.0.
