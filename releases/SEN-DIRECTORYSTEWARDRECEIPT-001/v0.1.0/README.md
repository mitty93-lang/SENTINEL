# DirectoryStewardReceipt v0.1.0

Review administrative ownership records before a directory group's annual sign-off. Finds groups that lack active, separate-team stewardship, use a steward as reviewer, or have an expired review. It does not examine permissions, contact a directory or change any account. Reports contain group labels and reasons only, not people's identifiers.

Run `python -I tool.py example.json` with Python 3.10+. Copy the example shape with local pseudonymous tokens for people, teams and groups, an explicit `as_of` calendar date, and the review's inclusive `review_through` date. Outputs use exit 0 for all groups ready, 1 for issues, 2 for invalid packets. The example passes; changing the backup's team to service-desk produces a same-team continuity issue.

Catalogue SEN-OF-10-02, directory security review extension. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
