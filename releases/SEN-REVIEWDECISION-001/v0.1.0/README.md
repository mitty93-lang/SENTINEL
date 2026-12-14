# ReviewDecision 0.1.0

ReviewDecision helps AI application support teams reconcile human review of already-flagged cases. The offline report joins redacted case exports with handling deadlines and review decisions, then names missing, late, unbound or self-approved handoffs. A ready record means the handoff is documented, even if the reviewer withheld output; the tool never inspects a prompt, output, or model itself.

Run `python tool.py example.json` with Python 3.10+. Supply the saved JSON shape in the example. Exit 0 means no declared coverage issue; 1 means review; 2 means invalid input. The maximum input is 8 MiB. This is an offline administrative report, not a system test. Catalogue SEN-OF-15-01. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
