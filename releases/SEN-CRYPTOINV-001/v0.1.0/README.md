# SENTINEL Algorithm Migration Inventory v0.1.0

Compile component owners' declared use of cryptography into an evidence-linked migration inventory. Review rows retain the asset, component, version, purpose and original labels. Each evidence ID is paired with the SHA-256 of the export it came from. Owner conflicts remain visible.

```sh
python tool.py --rules example-rules.json example-usage.json > inventory.json
python -m unittest -q
```

Pass up to 16 explicit usage-export JSON files. Use the schema and seven fields shown in the sample. Use opaque IDs for assets, owners and evidence, not private keys or raw evidence. Versions, assets and owners are case sensitive. Algorithm labels are case-insensitive and internal ASCII spaces collapse. Rules give explicit aliases and the list of canonical algorithms selected for review. Accepted purposes: signature, key-establishment, encryption, authentication, hash and other. A row appears once per asset, component, version, purpose and canonical algorithm. The report counts distinct assets per algorithm. Each file is limited to 2 MiB and total observations to 20,000. An invalid export exits 2 without emitting a partial inventory. Use Python 3.10 or newer.

The tool records the input declarations and the reviewer’s rules. It does not inspect targets, read keys, determine compliance, or endorse an algorithm from an empty review result.

See [PROVENANCE.md](PROVENANCE.md) and [TEST-RESULTS.txt](TEST-RESULTS.txt).

Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC. Engineering assistance: Clueweld (ChatGPT). License: LicenseRef-NULLIFY-Attribution-1.0.
