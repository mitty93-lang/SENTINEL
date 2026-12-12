# SENTINEL Advisory Remediation Evidence Reconciler v0.1.0

SEN-VECTOR-001: Reconcile supplied public advisory IDs and citations with authorized local remediation records. Identify missing records, unresolved items, claimed closures missing receipts, and records outside the supplied advisory set. The tool performs no network access or applicability scanning and does not establish exploitability or verify that a cited remediation succeeded.

```
python tool.py advisories.json records.json
python -m unittest -v
```

Python 3.10+, standard library. Supply a JSON list of advisory `id` and HTTPS `source` values and a separate list of local `id`, `status` and opaque `receipt` IDs. Closed dispositions require a non-null receipt. Open records stay open even when they have a receipt. Report output omits receipt IDs. Exit 0 indicates all listed items have recorded closure receipts, exit 1 flags unresolved or out-of-scope records, and exit 2 rejects invalid input.

The included DEMO records and example.invalid links are fictional. Use CVE IDs and their public advisory citations for real work.

Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC. Engineering assistance: Clueweld (ChatGPT).
