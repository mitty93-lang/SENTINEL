# CoverageHandoff 0.1.0

Build an owner-routed defensive evidence coverage packet. Each group has an id, owner and explicitly required redacted source labels; each receipt links a group, source, unique receipt label, and qualified or unavailable state. The report preserves attached qualified receipt IDs and separates absent and unavailable dependencies. Unknown groups, wrong source labels or duplicate receipt records are errors. It does not run a detector, collect traffic, or inspect rule contents.

Run `python tool.py example.json` with Python 3.10+. Supply the saved JSON shape in the example. Exit 0 means no declared coverage issue; 1 means review; 2 means invalid input. The maximum input is 8 MiB. This is an offline administrative report, not a system test. Catalogue SEN-OF-17-02. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
