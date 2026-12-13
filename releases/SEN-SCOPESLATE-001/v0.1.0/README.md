# ScopeSlate 0.1.0

**Check whether proposed document reviews fit approved assessment scope.** ScopeSlate compares the planned material, type of review, classification, date window and retention period with the written approval records you supply. It helps coordinators catch changes before starting an administrative assessment.

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. SENTINEL SEN-CY-02-01, Assessment scoping.

```sh
python tool.py example.json > scope-review.json
```

Use Python 3.10+ and the exact JSON fields in the example. The supported work types are policy-review, backup-record-review and training-record-review. Use opaque bundle aliases and public, internal or restricted classifications. An approval matches its exact bundle, assigned administrative work and classification. Include approval and proposed dates in YYYY-MM-DD; start and end are inclusive. Proposed evidence retention cannot exceed the approved cap (whole days following the review). The tool does not open the supplied document bundles or approve new scope on its own. In the sample, expiry and retention match their maximum bounds exactly.

Exit 0 means the supplied plan fits; 1 returns review findings; 2 rejects invalid inputs. Reports include task and approval IDs plus the exact input SHA-256. For authenticity and authority, check the underlying approval separately. ScopeSlate does not read assessment targets, issue commands, query systems, schedule tests or inspect file contents. Limits: 10,000 approvals and tasks each, 8 MiB per packet.
