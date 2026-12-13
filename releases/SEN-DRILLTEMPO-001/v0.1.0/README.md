# DrillTempo 0.1.0

**Score a fictional recovery drill from its recorded milestones.** DrillTempo rewards on-time evidence against a rubric you set before the exercise. It keeps late, failed, unverified and missing evidence separate, and calls out a missed required milestone even when the overall score is high.

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. SENTINEL SEN-CY-05-03, Exercise scoring.

```sh
python tool.py example.json > drill-score.json
```

Use Python 3.10+ with the exact sample structure. Name each rubric milestone, its elapsed-second deadline, its points and whether it is required. Record at most one adjudicated outcome per milestone: demonstrated, failed or unverified. Include an opaque evidence receipt, not another file, person, URL or command. Use one common stopwatch origin for the drill and an explicit as-of elapsed second. Evidence at the deadline can earn full points. Late results receive zero; future results are not counted; absent evidence becomes missing on the deadline. The sample earns 80 of 100 points and misses one optional item.

Exit 0 emits valid scoring (including exercises still in progress); 1 means a required milestone was missed; 2 rejects malformed input. The report includes input SHA-256 and the ledger receipt IDs. This assesses an already-run fictional backup, evidence review or continuity exercise, not the real service's readiness. It does not execute exercise actions, measure live systems or verify receipt authenticity. Caps: 2,000 milestones and observations each, a seven-day elapsed timeline and 8 MiB per packet.
