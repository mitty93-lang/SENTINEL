# InventoryJoin 0.1.0
Reconcile opaque inventory handles across approved static exports. This is a static review of supplied administrative declarations; no systems, files referenced by the records, or participants are contacted. Run `python tool.py example.json` with Python 3.10+. Exit 0 means all entries match the declared policy, 1 means human review, and 2 means invalid input.
Use unique lowercase opaque IDs and 64-character lowercase SHA-256 fingerprints. One or more entries are required per side. Export-only identifiers, missing identifiers, and an identifier whose declared fingerprints disagree are separated for review. This does not discover assets or establish that a fingerprint is authentic.
Catalogue SEN-CY-01-01. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
