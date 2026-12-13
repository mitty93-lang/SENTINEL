# LabBounds 0.1.0

**Review classroom VM plans before starting the lab.** LabBounds checks a saved plan for disabled networking, disabled host sharing, recent baseline snapshots and enough host resources to run every listed guest together. It prepares a review report without provisioning guests or contacting hosts.

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. SENTINEL SEN-CY-05-01, Lab configuration.

```sh
python tool.py example.json > lab-review.json
```

Use Python 3.10+ and the exact JSON structure in the sample. Each host has a VM CPU and memory budget excluding resources you reserve for the host itself. Each guest describes its host, vCPUs, memory in MiB, observed network mode, folder and clipboard sharing, and a saved baseline snapshot record or null. In this classroom profile, only the offline mode passes. Snapshot and review dates use YYYY-MM-DD. A snapshot exactly at the age cap is accepted, and budgets allow exact equality.

Exit 0 means the declared configuration matches the workbook rules; 1 means review; 2 means invalid input. Use pseudonymous IDs. The report includes SHA-256 of the packet, not snapshot receipts or any guest files. It does not prove isolation, validate that a snapshot can be restored, measure performance, run guests or inspect networks. Limits: 10,000 hosts and guests each, 8 MiB input.

Reference: [NIST SP 800-125, Guide to Security for Full Virtualization Technologies](https://csrc.nist.gov/pubs/sp/800/125/final).
