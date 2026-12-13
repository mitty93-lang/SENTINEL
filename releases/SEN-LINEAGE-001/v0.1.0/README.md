# SENTINEL Firmware Lineage Receipt v0.1.0

Assemble a declared firmware update history from a target release back to an operator-supplied anchor. The receipt lists releases in order and flags gaps, digest mismatches, cross-channel or cross-family links and cycles. It hashes the source export for handoff.

```sh
python tool.py example-lineage.json --target rel-3
python tool.py example-lineage.json --target rel-4
python -m unittest -q
```

Each record contains opaque release, family, channel, version and evidence identifiers, the declared artifact SHA-256, and an optional predecessor ID with its expected digest. An anchor is a supplied release ID, exact same digest, and evidence ID. The receipt stops at the first matching declared anchor. A matching chain is metadata corroboration against the supplied export, not signature validation or proof of authenticity. A gap is a valid result; malformed data exits 2 without a receipt. The tool never opens firmware binaries, contacts a vendor, or installs updates.

Python 3.10+ standard library, one 4 MiB input, up to 10,000 releases and 1,000 anchors. Capability SEN-CY-12-04. [Design reference and attribution](PROVENANCE.md) · [Tests](TEST-RESULTS.txt).

Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC. Engineering assistance: Clueweld (ChatGPT). License: LicenseRef-NULLIFY-Attribution-1.0.
