# DirectorySnapshotReview 0.1.0

Check whether direct user-only group memberships in a complete local SCIM JSON export reference inactive or missing users. Pair `users` and `groups` ListResponse objects in an envelope. Requires explicit user `active` and complete first pages; nested groups and pagination are deliberately unsupported. Reports group labels and counts without echoing user IDs or names. Use only redacted local snapshots. These records attest declarations, not permission enforcement.

Run `python tool.py example.json` (Python 3.10+). Exit 0 no findings, 1 findings, 2 unsupported input. No APIs, credentials or directory changes. See [RFC 7644](https://www.rfc-editor.org/rfc/rfc7644.html).

SEN-OF-10-02; Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
