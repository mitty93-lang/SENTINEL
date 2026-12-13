# ReviewSlot 0.1.0

**Find schedule conflicts before a defensive assessment starts.** ReviewSlot checks a proposed agenda against your staff availability, assignment skills and the order in which work must finish. It catches conflicts that coverage or budget summaries cannot see, such as assigning the same reviewer twice or starting an evidence review before its prerequisite finishes.

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. SENTINEL SEN-CY-20-03, Engagement planning.

## Quick start

Python 3.10 or newer, standard library only:

```sh
python tool.py example.json > agenda-review.json
```

The backup-evidence example has back-to-back tasks, with one task crossing two adjoining availability windows. Both are valid. Move the start of the second task earlier in a copy of the example to see both the overlap and the prerequisite finding.

## Export your agenda

Supply the exact JSON shape shown in the sample. `window` defines the engagement, `people` defines opaque person IDs and approved skills/availability, `work` lists authorized tasks with required skills and prerequisite IDs, and `agenda` assigns each scheduled work item to one person and one interval. IDs must be lowercase ASCII letters, digits, underscores or hyphens starting with a letter or digit. Times must be UTC in YYYY-MM-DDTHH:MM:SSZ format. Intervals are start-inclusive and end-exclusive; the next task can start at the first task's finish. Overlapping or adjoining availability windows merge; any genuine gap makes an assignment spanning it invalid.

Exit 0 means every item is scheduled and validates; 1 posts findings; 2 rejects malformed inputs, unknown prerequisite references or cycles. The report identifies work IDs and issue codes, and includes the input SHA-256. It does not show personnel IDs, contact anyone, infer skills, enforce authorization, alter a calendar or optimize assignments. Reconcile staff skills and availability before use. Accepts at most 2,000 people and work items subject to the 8 MiB input cap.

Assessment planning context: [NIST SP 800-53A Rev. 5](https://csrc.nist.gov/Pubs/sp/800/53/a/r5/final).
