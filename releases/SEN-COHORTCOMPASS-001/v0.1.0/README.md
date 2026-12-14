# CohortCompass 0.1.0

CohortCompass reconciles approved hands-on defensive training requirements with saved cohort-wide completion records. It flags assigned modules that are missing, stale, below threshold, on an obsolete revision, or only partly complete. Use aggregate counts and approved module labels only. It does not generate exercises, run labs, collect trainee identities or evaluate individual learners.

Run `python tool.py example.json` with Python 3.10+. Supply the saved JSON shape in the example. Exit 0 means no declared coverage issue; 1 means review; 2 means invalid input. The maximum input is 8 MiB. This is an offline administrative report, not a system test. Catalogue SEN-OF-05-02. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
