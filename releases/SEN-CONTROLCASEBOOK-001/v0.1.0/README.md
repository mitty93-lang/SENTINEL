# ControlCasebook 0.1.0

Assemble an effectiveness evidence matrix for offline administrative controls. Each control names an owner and required source labels. Each evidence row represents a previously recorded human review with unique receipt ID and pass, fail or not-tested outcome. Missing, contradictory, and failed evidence remain distinct; a conflict never counts as a pass. No systems are operated, and a pass describes the supplied records only.

Run `python tool.py example.json` with Python 3.10+. Supply the saved JSON shape in the example. Exit 0 means no declared coverage issue; 1 means review; 2 means invalid input. The maximum input is 8 MiB. This is an offline administrative report, not a system test. Catalogue SEN-OF-17-01. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
