# OrdinalReview 0.1.0

OrdinalReview extends the binary PairAgreement workflow to ordered scores such as low/medium/high. It accepts only aggregate agreement matrices, counts disagreements by distance, and computes exact raw agreement and linear/quadratic chance-adjusted weighted kappa. It does not treat fully concentrated marginals as perfect evidence and makes no ground-truth accuracy claim. It reads no ratings per person, raw alerts, rules or systems. The included fixture independently checks 6/7 raw agreement and weighted kappas 143/171 and 8/9.

Run `python tool.py example.json` with Python 3.10+. Supply the saved JSON shape in the example. Exit 0 means no declared coverage issue; 1 means review; 2 means invalid input. The maximum input is 8 MiB. This is an offline administrative report, not a system test. Catalogue SEN-OF-19-01. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
