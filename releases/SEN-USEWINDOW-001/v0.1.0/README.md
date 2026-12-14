# UseWindow 0.1.0

Review a responsible-use document register against dated independent oversight requirements. Supply a snapshot date, named policies and maximum inclusive days, then entries with an opaque ID, linked policy, open and close dates, owner and independent reviewer labels. The output distinguishes current/past/future windows and shows cases needing review for invalid duration or non-independent sign-off. It creates no operational access or enforcement.

Run `python tool.py example.json` with Python 3.10+. Supply the saved JSON shape in the example. Exit 0 means no declared coverage issue; 1 means review; 2 means invalid input. The maximum input is 8 MiB. This is an offline administrative report, not a system test. Catalogue SEN-OF-24-01. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
