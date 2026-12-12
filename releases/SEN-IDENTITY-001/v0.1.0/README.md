# SENTINEL Access Decision Evaluator v0.1.0

Recompute effective access decisions from a local authorization export. The program traverses nested group membership, applies deny precedence, and reports matching grant IDs for every decision. It never contacts an identity provider or modifies access.

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. Engineering assistance: Clueweld (ChatGPT).

Run `python tool.py example.json` with Python 3.10+. Use schema sentinel.access-export.v1 and normalize your source export to the structure shown in example.json. A membership links a user or child group to a parent group. A grant names a principal, resource, action and effect. A request names a user, resource and action, with optional expected allow or deny. Matching is exact; no wildcards, provider-specific inheritance or conditions are inferred. Default is deny. Exit 0 means all declared expectations matched, 1 means mismatches, 2 means invalid input. JSON goes to stdout; attribution and errors go to stderr.
