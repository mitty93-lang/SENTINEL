# AnchorTrace 0.1.0

**Check that a shared assessment evidence list has not changed since it was approved.** AnchorTrace records the sequence, identifiers and supplied file digests in a SHA-256 chain. With an independent trusted checkpoint, it can detect changes to the evidence list, dropped or added entries, and reordered records. It does not open the evidence files themselves.

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. SENTINEL SEN-CY-22-01, Assessment evidence integrity.

```sh
python tool.py verify example.json checkpoint.json
```

Use Python 3.10+ and the exact JSON shape in the sample. Each evidence entry needs an opaque unique ID, an in-order position starting at one and the lowercase SHA-256 of the evidence artifact. Keep source digests and positions stable. To derive a new checkpoint from an independently approved snapshot, use:

```sh
python tool.py checkpoint approved-snapshot.json > separate-checkpoint.json
```

Store or sign that checkpoint through a separate trusted channel; checkpoint mode does not itself authenticate the input. If a reviewer receives both the evidence list and checkpoint from an untrusted source, a match does not establish integrity. This tool compares one complete snapshot rather than certifying an append-only history or providing an inclusion proof.

The chain starts with SHA-256 of ASCII “AnchorTrace v1 collection”, a NUL byte and the collection ID. Each step hashes ASCII “AnchorTrace v1 row”, a NUL byte, previous digest bytes, an unsigned eight-byte big-endian position, a one-byte ID length, ID bytes and 32 digest bytes. IDs use lowercase alphanumeric ASCII plus hyphen or underscore, 1–64 characters. Checkpoints name the collection, record count and final SHA-256. Verification scores: exit 0 exact match, 1 mismatch, 2 malformed input. The output does not list evidence hashes or IDs. Limits: 50,000 entries and 8 MiB per input.
