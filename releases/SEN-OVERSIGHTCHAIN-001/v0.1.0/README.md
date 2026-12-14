# OversightChain 0.1.0

Produce a local procurement oversight chain from required administrative stages and dated receipts. Provide as_of, ordered stages with authorized role labels, and independent case event registers. The report identifies missing or future evidence, duplicate stages, late prerequisites and repeated reviewer labels across stages. It does not validate legal compliance, contact suppliers or initiate any purchase.

Run `python tool.py example.json` with Python 3.10+. Supply the saved JSON shape in the example. Exit 0 means no declared coverage issue; 1 means review; 2 means invalid input. The maximum input is 8 MiB. This is an offline administrative report, not a system test. Catalogue SEN-OF-24-02. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
