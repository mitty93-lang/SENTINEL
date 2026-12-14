# SupportSpan 0.1.0

SupportSpan reconciles declared product support periods with maintenance commitments for each constituent component. It joins overlapping and adjacent coverage, reports exact uncovered calendar ranges and separates a proven zero gap from absent evidence. Use opaque component and edition labels. It does not inspect software, vulnerabilities, targets or live environments, and makes no legal determination.

Run `python tool.py example.json` with Python 3.10+. Supply the saved JSON shape in the example. Exit 0 means no declared coverage issue; 1 means review; 2 means invalid input. The maximum input is 8 MiB. This is an offline administrative report, not a system test. Catalogue SEN-OF-03-02. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
