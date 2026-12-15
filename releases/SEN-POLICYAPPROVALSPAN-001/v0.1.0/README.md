# PolicyApprovalSpan v0.1.0

Trace continuity of the signed administrative record for a policy’s published revisions. Flag internal gaps, overlap, approval after effective date and owner self-review. It reads a local policy evidence packet and contains no individual entitlements, access rules or credentials. It neither evaluates nor changes actual permissions.

Run `python -I tool.py example.json` with Python 3.10+. Intervals use inclusive calendar dates, in a single organizational calendar. Only gaps between supplied published revisions are measured; the first or last revision is not assumed to exist forever. Reviewers are declared IDs, not cryptographic signature validation. The sample passes contiguous half-year revisions. Moving the second effective date from July 1 to July 2 flags a one-day gap. Exit 0: no review issues; 1: review; 2: invalid input.

Catalogue SEN-CY-10-01, access policy evaluation documentary extension. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
