# CaseHandoff 0.1.0

**Rebuild the queue for a defensive assessment from its saved handoff log.** CaseHandoff checks who opened, assigned, submitted, reviewed or reopened each case. It stops at the first broken handoff rather than guessing whether later entries validly closed the work.

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. SENTINEL SEN-CY-23-01, Assessment workflow management.

```sh
python tool.py example.json > queue-review.json
```

Use Python 3.10 and the sample's exact JSON shape. The coordinator opens or assigns a case and may reopen a closed case. The assigned assessor submits it. A named reviewer other than that assessor can return or accept it. Return keeps the current assignment; reopen removes it. Submit, return, accept and reopen require recorded evidence IDs. Events use per-case sequence numbers starting at one and UTC seconds in YYYY-MM-DDTHH:MM:SSZ format. Same-second events use sequence order; entries after the inclusive as-of time do not advance state.

The output lists states, case IDs, applied sequence numbers, first detected faults and the input SHA-256. It omits actor IDs. Exit 0 means the supplied log is valid, even if cases are still open. Exit 1 means a recorded transition needs review, and exit 2 rejects malformed records. Inputs are not changed. The tool trusts your saved actor aliases, reviewer lists and receipts as administrative evidence; it does not sign records, contact a ticketing system, make assignments or run security tests. Limits: 2,000 cases, 50,000 events and 8 MiB.
