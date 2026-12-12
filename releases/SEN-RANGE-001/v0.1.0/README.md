# SENTINEL Range Fixture Preflight v0.1.0

Check an offline range manifest before an exercise. Finds declared external egress, public or overlapping networks, duplicate or misplaced node addresses, missing fixtures, and SHA-256 mismatches. It checks declarations and local files; it does not prove runtime isolation or contact a network.

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. Engineering assistance: Clueweld (ChatGPT).

Run `python tool.py example.json` with Python 3.10+. The JSON manifest uses schema sentinel.range-manifest.v1, a boolean external_egress, arrays of networks in CIDR notation and nodes with id and literal ip, and fixtures with a relative path and lowercase sha256. Use private IPv4 CIDRs or IPv6 unique-local CIDRs. Keep relative fixtures inside the manifest directory. Exit 0 means checks matched, 1 means findings, 2 means invalid input. JSON goes to stdout; attribution and errors go to stderr.
