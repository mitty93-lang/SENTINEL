# ProfileAction 0.1.0

ProfileAction compares a declared current security profile with selected target outcomes. It flags absent, unmet or stale evidence and links each gap to an owner's dated action. NIST's organizational profile method separates current from target posture ([NIST SP 1301](https://csrc.nist.gov/pubs/sp/1301/final)); this independent tool applies that distinction to user-defined IDs and fictional examples. It neither interprets law nor scores compliance, probes systems, or handles technical evidence contents.

Run `python tool.py example.json` with Python 3.10+. Supply the saved JSON shape in the example. Exit 0 means no declared coverage issue; 1 means review; 2 means invalid input. The maximum input is 8 MiB. This is an offline administrative report, not a system test. Catalogue SEN-OF-18-03. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
