# BinaryReceipt 0.1.0

BinaryReceipt reconciles declared candidate artifact size and digest against independently recorded build and reviewer receipts. It shows the missing, mismatched or stale record for each opaque artifact name, and rejects approval by the release or build owner. It reads metadata only: no binary bytes, software execution, analysis, device APIs or external services.

Run `python tool.py example.json` with Python 3.10+. Supply the saved JSON shape in the example. Exit 0 means no declared coverage issue; 1 means review; 2 means invalid input. The maximum input is 8 MiB. This is an offline administrative report, not a system test. Catalogue SEN-OF-07-01. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
