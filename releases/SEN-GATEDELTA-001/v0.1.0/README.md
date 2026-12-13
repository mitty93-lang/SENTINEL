# GateDelta Rule Decision Review 0.1.0

GateDelta helps control reviewers compare the recorded outcomes of benign administrative policy examples before and after a rule change. It matches results against a predeclared case register and separates approved direction-specific changes from unapproved changes and missing baseline/candidate evidence. It does not open, execute or tune rules, collect events, or interact with live systems.

```sh
python -B tool.py example.json > review.json
python -B -m unittest discover -v
```

Python 3.10+ standard library. Exit 0 means every agreed case was unchanged or changed exactly as approved, 1 means one or more cases need review, and 2 means invalid input. The report includes recorded input digest, evidence record labels and approval receipt labels.

Provide a JSON packet up to 8 MiB with integer schema 1, snapshot date on, cases, baseline, candidate and approvals. Case rows have id and category; snapshot rows have case, decision and record. Decisions are retain, archive or manual-review. Approval rows have case, from, to, starts, ends and receipt. ISO dates and inclusive approval bounds apply. IDs and labels contain up to 64 lowercase letters, digits, hyphens or underscores, starting with a letter or digit. The four sections each accept up to 20,000 rows; cases must be nonempty and unique, each snapshot can have at most one row per case, and each case has at most one change approval. Missing records never count as approved transitions.

GateDelta compares recorded outcomes only. It does not verify identity, confirm rule implementation, judge the correctness of an accepted change, or assess threat detection.

Catalogue: SEN-CY-19-03 Rule regression analysis. Created by Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. License: LicenseRef-NULLIFY-Attribution-1.0.
