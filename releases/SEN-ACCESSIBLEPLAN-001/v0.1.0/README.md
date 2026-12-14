# AccessiblePlan 0.1.0

Compare declared assessment options by lifecycle cost, staff availability and essential deliverable coverage using exact integer cents. The assessor declares opaque budget labels; each option names upfront and annual costs, years and its required and supported deliverables. The report reports monetary and staff deltas and missing coverage without recommending or making any purchase.

Run `python tool.py example.json` with Python 3.10+. Supply the saved JSON shape in the example. Exit 0 means no declared coverage issue; 1 means review; 2 means invalid input. The maximum input is 8 MiB. This is an offline administrative report, not a system test. Catalogue SEN-OF-20-03. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
