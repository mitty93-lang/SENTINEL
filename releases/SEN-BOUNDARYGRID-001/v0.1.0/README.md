# BoundaryGrid 0.1.0

**Review whether a saved set of zone rules matches the approved segmentation policy.** BoundaryGrid compares abstract source, destination and service aliases in an export against your authorized baseline. It reports unexpected pairs, expired exceptions and required entries missing from the export. Nothing is sent to or queried from a network.

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. Catalogue SEN-CY-09-04, Network segmentation review.

```sh
python tool.py example.json > policy-review.json
```

Use Python 3.10+ and the exact JSON structure in the sample. Use abstract zone and service aliases, not actual IPs, hostnames, URLs or ports. A tuple is directional: desktop to archive is not archive to desktop. Approved baseline tuples may be required or optional. A dated exception covers only one exact additional tuple, and its start and expiry dates are inclusive. Exceptions cannot overlap the baseline or duplicate one another. The example passes on the expiry date and flags one rule the following day.

The report includes mismatched aliases, observed receipt IDs and exact input SHA-256. Exit 0 matches supplied policy; 1 reports findings; 2 rejects malformed input. Review the export for completeness. This does not interpret raw vendor access control lists, rule precedence, implicit denies, group expansion, NAT, reachability, live network state or actual enforcement. Limits: 256 named zones, 1,024 service aliases, 50,000 tuples per list, and 8 MiB input.

Domain reference: [CISA Trusted Internet Connections Cloud Use Case](https://www.cisa.gov/sites/default/files/2025-07/CISA%20TIC%203.0%20Cloud%20Use%20Case%20v1.2.pdf), on segmentation and least privilege.
