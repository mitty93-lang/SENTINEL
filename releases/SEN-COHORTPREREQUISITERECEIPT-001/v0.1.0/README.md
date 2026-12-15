# CohortPrerequisiteReceipt v0.1.0

Check saved, aggregate cohort completion receipts against a declared module sequence. Flags missing prerequisites and records that do not prove a prerequisite finished on an earlier calendar day. Detects accidental dependency cycles before reviewing receipts. The program does not deliver training, inspect course content, run a lab or process learner identities.

Run `python -I tool.py example.json` with Python 3.10+. Provide module labels, prerequisite lists, and dated cohort-level receipts; an empty receipt list means no completed work to check. With calendar-date granularity, same-day receipts do not establish order. The sample passes orientation first, then policy then evidence; changing the evidence workshop date to precede policy triggers review. Exit 0 no sequence flags in supplied evidence, 1 review, 2 invalid.

Catalogue SEN-OF-05-02, training administration extension only. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
