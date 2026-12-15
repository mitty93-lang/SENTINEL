# RestatementReceipt v0.1.0

Reconcile changes to historical aggregate counts between two public-report drafts against separately approved correction receipts. It flags removed historical rows, retrospective additions, undocumented changes, mismatched receipt values, and approvals made by the publisher or outside the dated review window. No technical records or individual cases belong in this tool.

Run `python -I tool.py example.json` with Python 3.10+. Provide the supplied JSON shape. Each metric/period pair occurs once per edition and once at most in the correction receipts. Period is the ISO date of the reporting period end; the prior publication date defines the historical cutoff. Use nonnegative integer counts; JSON null means no disclosed count, never zero. The sum across known corrections is a check total, not a combined performance indicator.

The fixture changes a published count from 24 to 26 with an independent approval, preserves an undisclosed row, and publishes a new reporting period. A receipt saying 27 fails the count check. Exit 0: no review flags, 1: review flags, 2: invalid input. Reviewer identifiers are declared evidence, not verified signatures. Only aggregate records; no accounts, websites or publication actions.

Catalogue SEN-OF-18-02, public accountability research extension. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
