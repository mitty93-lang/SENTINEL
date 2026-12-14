# AssuranceCalendar 0.1.0

Build an offline reassessment queue from control ownership, evidence recency and time-limited exceptions. A qualifying independent receipt must be inside the owner-declared window; an exception with a matching control ID preserves the due date and separately records deferral. Recent rejection blocks deferral. The tool sends no events or notifications and runs no assessment.

Run `python tool.py example.json` with Python 3.10+. Supply the saved JSON shape in the example. Exit 0 means no declared coverage issue; 1 means review; 2 means invalid input. The maximum input is 8 MiB. This is an offline administrative report, not a system test. Catalogue SEN-OF-23-03. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
