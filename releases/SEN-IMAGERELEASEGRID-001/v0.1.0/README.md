# ImageReleaseGrid 0.1.0

Reconcile a saved multi-platform container index declaration against a pinned release matrix and recorded platform validations. Input uses JSON with as_of, max_receipt_age, required pins and actual manifest entries (opaque platform label and 64 lowercase hex digest), plus dated receipt records. Extra platforms, missing entries, digest mismatches, and absent, stale or contradictory approvals block review. The program verifies declared records only; it does not open an image, obtain identities, run containers, access a registry or assert image authenticity.

Run `python tool.py example.json` with Python 3.10+. Supply the saved JSON shape in the example. Exit 0 means no declared coverage issue; 1 means review; 2 means invalid input. The maximum input is 8 MiB. This is an offline administrative report, not a system test. Catalogue SEN-OF-11-02. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
