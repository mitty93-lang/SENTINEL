# RoleDelta 0.1.0

RoleDelta helps access-control reviewers qualify proposed changes to a declared role-function matrix. Give it baseline and candidate administrative snapshots with opaque role labels plus approval receipts for each addition and removal. It surfaces role transfers, missing or expired receipts, and self-approval. It does not accept credentials, evaluate a live service, grant access or infer access beyond the supplied records.

Run `python tool.py example.json` with Python 3.10+. Supply the saved JSON shape in the example. Exit 0 means no declared coverage issue; 1 means review; 2 means invalid input. The maximum input is 8 MiB. This is an offline administrative report, not a system test. Catalogue SEN-OF-10-03. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
