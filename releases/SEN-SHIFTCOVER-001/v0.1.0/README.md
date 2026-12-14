# ShiftCover 0.1.0

ShiftCover audits human review desk staffing promises using saved shift receipts and a required minimum reviewer count. It calculates exact understaffed UTC intervals and never double-counts one reviewer with overlapping assignments. This is staffing evidence, not detection capability or monitoring: no alert data, rules, sensors, system locations or automation is read or touched.

Run `python tool.py example.json` with Python 3.10+. Supply the saved JSON shape in the example. Exit 0 means no declared coverage issue; 1 means review; 2 means invalid input. The maximum input is 8 MiB. This is an offline administrative report, not a system test. Catalogue SEN-OF-19-03. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
