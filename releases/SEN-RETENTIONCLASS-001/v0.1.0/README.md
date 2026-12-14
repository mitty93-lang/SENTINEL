# RetentionClass 0.1.0

Assess whether a benign records-handling training programme has adequate follow-up results after course completion. Supply one aggregate result per cohort and timepoint, independent thresholds by course, a snapshot date and due windows. Keep pending, missing, inadequate-size, late and performance cases distinct. Rate and loss checks use exact basis points; course results never establish whether the same individuals passed at both timepoints. The tool accepts no people, messages, campaigns, links, endpoints or tests.

Run `python tool.py example.json` with Python 3.10+. Supply the saved JSON shape in the example. Exit 0 means no declared coverage issue; 1 means review; 2 means invalid input. The maximum input is 8 MiB. This is an offline administrative report, not a system test. Catalogue SEN-OF-16-03. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
