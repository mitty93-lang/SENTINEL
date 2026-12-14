# PublicationWindow 0.1.0

PublicationWindow helps documentation stewards find outdated public document approvals from a saved revision register. It identifies unexpectedly overlapping publication intervals, expired approvals and unreviewed or self-approved active editions. Same-day replacement does not overlap. Only opaque labels, dates and documentary receipts are accepted. No URLs, pages, systems, document contents or discovery are involved.

Run `python tool.py example.json` with Python 3.10+. Supply the saved JSON shape in the example. Exit 0 means no declared coverage issue; 1 means review; 2 means invalid input. The maximum input is 8 MiB. This is an offline administrative report, not a system test. Catalogue SEN-OF-01-03. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
