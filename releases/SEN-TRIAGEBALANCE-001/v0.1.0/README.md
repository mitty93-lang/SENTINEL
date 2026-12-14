# TriageBalance 0.1.0

TriageBalance gives a defensive review team a reproducible picture of the administrative review workload by anonymized alert family. Compare only saved daily aggregate categories, track missing days separately from explicitly observed zero, and surface review coverage and benign-share overages using integer-exact thresholds. Requires-review counts are not evidence of true positives, and benign-share counts are not a false-positive rate. The tool reads no rules, queries, raw alerts, addresses, event data or target information.

Run `python tool.py example.json` with Python 3.10+. Supply the saved JSON shape in the example. Exit 0 means no declared coverage issue; 1 means review; 2 means invalid input. The maximum input is 8 MiB. This is an offline administrative report, not a system test. Catalogue SEN-OF-19-02. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
