# IndependenceSlate 0.1.0

IndependenceSlate helps assessment coordinators reconcile a proposed independent engagement with declared interests and a current written attestation. Supply opaque IDs, review dates, a lookback policy and role declarations. The report shows which documented interests overlap the review window and flags self-approval or stale scope evidence. It does not collect personal data or investigate undisclosed interests.

Run `python tool.py example.json` with Python 3.10+. Supply the saved JSON shape in the example. Exit 0 means no declared coverage issue; 1 means review; 2 means invalid input. The maximum input is 8 MiB. This is an offline administrative report, not a system test. Catalogue SEN-OF-22-01. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
