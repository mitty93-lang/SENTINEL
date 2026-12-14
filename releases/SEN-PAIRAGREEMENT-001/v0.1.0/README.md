# PairAgreement 0.1.0

PairAgreement checks whether two human reviewers of historical defensive quality samples recorded consistent decisions before a validation handoff. It accepts only an aggregate 2-by-2 table for two categories (row reviewer A, column reviewer B). It reports exact raw agreement and chance-adjusted Cohen's kappa, missing paired cases and reviewer collisions. It does not measure accuracy without ground truth and reads no rules, samples, detections, hosts or systems.

Run `python tool.py example.json` with Python 3.10+. Supply the saved JSON shape in the example. Exit 0 means no declared coverage issue; 1 means review; 2 means invalid input. The maximum input is 8 MiB. This is an offline administrative report, not a system test. Catalogue SEN-OF-19-01. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
