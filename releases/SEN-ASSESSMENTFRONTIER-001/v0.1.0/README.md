# AssessmentFrontier 0.1.0

AssessmentFrontier extends single-option affordability analysis to complete defensive assessment work plans. Declare alternative tasks for each required group, integer costs in one common currency's minor units, and staff minutes. It computes exact nondominated plans and identifies which fit both caps. It discards strictly worse plans and picks a deterministic representative for ties. Inputs contain user-defined task labels and estimated resources only; no vendors, purchases, forecasts, system actions or offensive assessments are involved.

Run `python tool.py example.json` with Python 3.10+. Supply the saved JSON shape in the example. Exit 0 means no declared coverage issue; 1 means review; 2 means invalid input. The maximum input is 8 MiB. This is an offline administrative report, not a system test. Catalogue SEN-OF-20-03. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
