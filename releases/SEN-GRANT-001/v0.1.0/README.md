# SENTINEL Permission Change Reconciler v0.1.0

Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC. Market capability SEN-CY-10-04.

Compare two local direct-grant snapshots for one scope against a supplied approval export. Identify additions and removals without a matching change record, approvals that did not appear in the second snapshot, and matching claims that did not cover the full observation window. The tool checks exact principal, resource, permission and operation. It reads only the three named files and never connects to an identity system or changes permissions.

```sh
python tool.py before.json after.json approvals.json
python tool.py before.json after.json approvals.json --require-reconciled
python -m unittest discover -v
```

Runtime: Python 3.10+ standard library. Each snapshot has a `scope`, `captured_at` (whole-second UTC `YYYY-MM-DDTHH:MM:SSZ`) and a `grants` list of `principal`, `resource`, `permission` records. The approval file uses the same `scope` and an `approvals` list with those three fields plus `action` (grant or revoke), `ticket`, `approved_at` and `expires_at`. Inputs use case-sensitive stable identifiers. Provide complete exports from the same system taken in order. Use scoped pseudonyms where possible; the report includes the submitted identifiers and ticket IDs.

The scanner matches only approvals that cover the entire interval. Snapshot exports establish neither the event time nor intermediate changes, so a narrower approval needs separate review. It does not verify signatures, check the authority of the ticket issuer, infer inherited permissions, or assert intent. It returns 0 for a valid report, 2 for invalid input, and 3 with `--require-reconciled` and observed exceptions or an approval that covered the full window without an observed change.

[Provenance and scope](PROVENANCE.md) · License: LicenseRef-NULLIFY-Attribution-1.0.
