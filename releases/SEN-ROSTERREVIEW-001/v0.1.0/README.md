# RosterReview 0.1.0

Reconcile an offline directory recertification packet from separate opaque roster, role, binding and reviewer exports. Role records specify accountable team and freshness days. The roster uses opaque active, inactive or departed labels. Bindings join to an exact role and have an entitlement end date. Review records can retain or revoke exact binding IDs. The tool flags unlisted members, inactive or departed labels, expired entitlement, self-review, missing or conflicting recent receipts, and revocation recommendations. It does not contact the directory, change access, identify people, or read credentials.

Run `python tool.py example.json` with Python 3.10+. Supply the saved JSON shape in the example. Exit 0 means no declared coverage issue; 1 means review; 2 means invalid input. The maximum input is 8 MiB. This is an offline administrative report, not a system test. Catalogue SEN-OF-10-02. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
