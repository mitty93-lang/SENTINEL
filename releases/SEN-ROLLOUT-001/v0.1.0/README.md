# SENTINEL Rollout Replica Reconciler v0.1.0

Compare intended rollout digests and replica counts with a previously exported observation set. The receipt separates matching, differing and unknown digests, replica shortfalls or excess, and workloads absent from the intended rollout. It preserves opaque evidence references and the SHA-256 of the export.

```sh
python tool.py example-rollout.json > rollout-receipt.json
python -m unittest -q
```

Supply the exact schema and fields shown in the example. Group keys are scope, workload and container; use opaque IDs. Expected digests use `sha256:` followed by 64 hexadecimal digits. Observed records use the same digest form or null for unknown. Tags are not treated as evidence of identity. Expected replica counts may be zero. Deduplicate the observation export by replica before supplying it. Use the same image identity level for both sides: an index digest is not interchangeable with a platform manifest digest.

A match describes the supplied export, not the current cluster or an image signature. This Python 3.10+ standard-library tool does not connect to a cluster or registry, read images or deploy anything. Limits: 4 MiB, 5,000 targets and 20,000 replica rows. Capability SEN-CY-11-04. [Design notes](PROVENANCE.md) · [Tests](TEST-RESULTS.txt).

Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC. Engineering assistance: Clueweld (ChatGPT). License: LicenseRef-NULLIFY-Attribution-1.0.
