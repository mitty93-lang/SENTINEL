# ImpactLedger 0.1.0

**See what evidence is missing from a human rights due-diligence review.** ImpactLedger checks the documented sequence from assessment and consultation through mitigation and independent verification. Where the review owner requires remedy, it stays open until a remedy record is present. The tool supports administrative oversight of proposed and existing technology procurements.

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. SENTINEL SEN-CY-24-02, Human rights due diligence.

```sh
python tool.py example.json > review-gaps.json
```

Use Python 3.10 or newer. The sample is an accessibility review with all five documented milestones. Change the verifier in a copy to the case owner or a listed mitigation actor: the verification step will remain open.

## Map saved evidence

A case has an opaque ID, owner pseudonym, opening and due dates, and an explicit remedy requirement. Evidence rows refer to case, milestone, actor pseudonym, date and outcome (`recorded` or `unresolved`). Keep actual names and confidential notes outside the packet. Use unique case and evidence identifiers and the exact fields shown in the sample. Dates are YYYY-MM-DD; the as-of date and due date are inclusive. Records on the same day do not establish intraday ordering. The latest eligible day for each milestone governs; an unresolved record on that day blocks it. A verifier must differ from the owner and from every actor in the eligible mitigation record set.

Exit 0 means every case has the required saved records; 1 means review; 2 rejects malformed input. The report lists evidence IDs, the first gap, and overdue or late-completion markers without printing actor IDs. It does not determine whether harms have been addressed, confirm consent or identity, make legal findings, authorize a procurement, or follow evidence references. Limits: 2,000 cases, 16,000 evidence rows, 8 MiB.

Reference: [OECD Due Diligence Guidance for Responsible Business Conduct](https://www.oecd.org/content/dam/oecd/en/publications/reports/2018/02/oecd-due-diligence-guidance-for-responsible-business-conduct_c669bd57/15f5f4b3-en.pdf). The local milestone checker is not an implementation or certification of the full OECD process.
