# CitableChange 0.1.0

Calculate a change only between comparable, already public administrative aggregate records with the same unit and definition, nonoverlapping periods, and counts meeting a minimum publication floor. The report preserves source reference labels and reports a delta only if every rule passes. It accepts no person-, incident-, or target-level records and never retrieves cited documents. The threshold reduces direct disclosure in the output, but is not a full privacy framework.

Run `python tool.py example.json` with Python 3.10+. Supply the saved JSON shape in the example. Exit 0 means no declared coverage issue; 1 means review; 2 means invalid input. The maximum input is 8 MiB. This is an offline administrative report, not a system test. Catalogue SEN-OF-24-03. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
