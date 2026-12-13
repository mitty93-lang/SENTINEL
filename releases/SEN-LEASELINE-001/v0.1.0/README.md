# LeaseLine 0.1.0

**Find temporary cloud permissions that do not match their approval tickets.** LeaseLine compares saved access-lease records with the scope, role, subject and lifetime that an independent approver authorized. It also marks leases still recorded active after the approved interval. Teams can use it to triage permission exports before a review.

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. SENTINEL catalogue SEN-CY-11-03, Cloud permission review.

```sh
python tool.py example.json > lease-review.json
```

Use Python 3.10+ and the exact JSON fields in the sample. Use stable opaque aliases for subject, scope, role, approvals and leases. No account secrets, resource addresses or credentials are needed. Provide an as-of UTC timestamp and integer minute limits, keeping source exporter times in YYYY-MM-DDTHH:MM:SSZ. The ticket window contains the entire lease; intervals are start-inclusive/end-exclusive, and an approval recorded at the start timestamp is accepted. Supplied ticket status is evaluated as of the requested time. Active leases with at most the warning period remaining get a review notice. The output does not print subject, scope, role or approver aliases.

Exit 0 matches the supplied requirements, 1 returns findings or expiry warnings, and 2 rejects invalid inputs. Reports include the exact input SHA-256. Use independently verified approval and permission exports. This does not query or change cloud permissions, infer effective access, combine wildcard rules, verify authorizer identity or capture an actual audit trail. Limits: 50,000 records per input array and 8 MiB per packet.

Domain reference: [Microsoft Entra PIM time-bound Azure role assignments](https://learn.microsoft.com/en-us/azure/active-directory/privileged-identity-management/pim-resource-roles-assign-roles). LeaseLine uses a portable normalized format, not a native Entra export parser.
