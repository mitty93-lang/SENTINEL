# ReviewRunbook 0.1.0

Checks documentary review handoffs for assigned owners and evidence receipt labels. Steps have approval, evidence or handoff phases; all explicitly required steps need a recorded receipt. No test execution, targets, or integrations.

Run `python tool.py example.json` with Python 3.10+. Supply the saved JSON shape in the example. Exit 0 means no declared coverage issue; 1 means review; 2 means invalid input. The maximum input is 8 MiB. This is an offline administrative report, not a system test. Catalogue SEN-CY-02-02. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
