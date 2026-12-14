# APIReceiptMatrix 0.1.0

APIReceiptMatrix helps Android release teams map their declared API support range to the saved validation receipts for the exact candidate build. It rejects policy gaps and overlapping API bands, then identifies missing evidence, a wrong binary digest, a test outside the claimed band, and self-approval. Each receipt covers a declared sampling band, not every Android version. It never installs, starts, or inspects APKs or devices.

Run `python tool.py example.json` with Python 3.10+. Supply the saved JSON shape in the example. Exit 0 means no declared coverage issue; 1 means review; 2 means invalid input. The maximum input is 8 MiB. This is an offline administrative report, not a system test. Catalogue SEN-OF-13-01. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
