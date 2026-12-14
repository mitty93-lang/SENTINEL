# HardwareIntake 0.1.0

HardwareIntake helps an equipment receiving team review whether a delivery lot has enough independent, complete inspection receipts before a handoff. Give it saved administrative records containing opaque sample labels and your own inspection policy. It reports the sample threshold, accepted inspections, and the exact unit-level checks that need follow-up. It does not touch devices, validate provenance beyond supplied declarations, or certify a shipment.

Run `python tool.py example.json` with Python 3.10+. Supply the saved JSON shape in the example. Exit 0 means no declared coverage issue; 1 means review; 2 means invalid input. The maximum input is 8 MiB. This is an offline administrative report, not a system test. Catalogue SEN-OF-12-01. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
