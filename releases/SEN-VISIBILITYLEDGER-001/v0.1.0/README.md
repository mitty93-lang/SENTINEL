# VisibilityLedger Publication Review 0.1.0

VisibilityLedger helps documentation teams spot inconsistent publication approvals using a redacted, pre-existing inventory of their own assets. It flags stale, unknown and future-dated visibility records, and requires matching policy approval for a document declared public or unlisted.

```sh
python -B tool.py example.json > visibility-review.json
python -B -m unittest discover -v
```

Python 3.10+ standard library. Exit 0 means no record needs review, 1 means one or more do, and 2 means the register is invalid. The tool accepts no URLs or endpoint addresses, makes no network requests or discovery, and does not read document files or verify how they are actually shared.

Provide JSON up to 8 MiB with integer schema 1, as_of date, max_age_days (0–3,660), inventory (1–20,000) and approvals (up to 30,000). Inventory rows contain id, label (published, organization-only, unlisted, or unknown) and observed date. An approval contains asset (the inventory ID), id (receipt label), visibility (published or unlisted), starts and ends. Use ISO dates YYYY-MM-DD and labels of 1–64 lowercase letters, digits, underscores or hyphens starting with a letter or digit. Inventory IDs and approval IDs each remain unique. Approval must be a single matching grant in effect at both the observation and snapshot dates, inclusive. This is a recorded eligibility check, not an audit of public networks.

Catalogue: SEN-CY-01-02 External exposure assessment. Created by Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. License: LicenseRef-NULLIFY-Attribution-1.0.
