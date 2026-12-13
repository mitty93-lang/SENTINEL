# GrantReceipt 0.1.0

**Check whether recorded clerical agent actions fit the approval already given.** GrantReceipt compares saved events with an exact agent, task and capability approval. It identifies revoked, expired or missing approvals and a single-use receipt reused by multiple otherwise eligible events.

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. SENTINEL SEN-CY-15-03, Agent authorization review.

```sh
python tool.py example.json > approvals-review.json
```

Use Python 3.10+ and the exact keys in the example. Only the normalized values format-report, summarize-worksheet and compute-totals are accepted. Grant and event fields use opaque aliases, not prompts, filenames or personal identifiers. All timestamps are UTC seconds in YYYY-MM-DDTHH:MM:SSZ. A grant is valid starting at its issue time and stops at expiry or revocation, whichever is earlier. When two otherwise valid events cite one single-use grant, both are marked for review rather than arbitrarily assigning approval to one. Events beyond the inclusive report cutoff are rejected.

Exit 0 means supplied records match, 1 indicates review findings, and 2 rejects invalid input. Reports include referenced IDs and input SHA-256 but not actor or task aliases. This checks records; it does not validate consent authenticity, authorize new work, run an agent, issue grants or contact systems. Cap: 50,000 rows per array and an 8 MiB packet.
