# FixReceipt Remediation Verification 0.1.0

FixReceipt helps remediation coordinators check whether each required deployment cohort has current independent evidence for the exact release digest being reviewed. It distinguishes missing, stale, mismatched and contradictory receipts from verified outcomes. It evaluates saved metadata only; it does not test a fix, deploy software or contact systems.

```sh
python -B tool.py example.json > remediation-review.json
python -B -m unittest discover -v
```

Python 3.10+ standard library. Exit 0 means all required cohorts have matching, current independent verification receipts, 1 means review is needed, and 2 means invalid input.

Supply JSON up to 8 MiB with integer schema 1, as_of, implemented, sha256 (intended release digest), implementer, cohorts and receipts. Cohort rows have id and max_age_days (0–3660). Receipt rows have id, cohort, reviewer, reviewed, sha256 and outcome (verified, failed or unconfirmed). Use 1–20,000 cohorts and no more than 30,000 receipts, designated with unique lowercase labels of 1–64 letters, digits, underscores or hyphens beginning with a letter or digit. Dates use YYYY-MM-DD and digests are 64 lowercase hexadecimal digits.

Receipts before implementation, after the review cutoff, or from the implementation team do not qualify. For each cohort, the most recent inclusive date is assessed; disagreements on that date are flagged, and an older pass cannot override a newer wrong-digest, failed or unconfirmed record. The evaluator does not validate signatures, verify real-world team independence, infer a successful rollout or disclose technical finding contents.

Catalogue: SEN-CY-21-04 Remediation verification. Created by Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. License: LicenseRef-NULLIFY-Attribution-1.0.
