# OciBlobReceipt 0.1.0

Verify that local blob bytes match size and SHA-256 descriptors in an OCI image manifest. Supply one JSON envelope with `manifest` and `blobs` (digest to strict base64), up to the CLI input limit. Intended for small sampled offline export sets. The sample was built from a benign README tar layer and an OCI config. It does not unpack bytes, verify signatures, establish publisher identity, or inspect a running image. Reference: [OCI content descriptors](https://github.com/opencontainers/image-spec/blob/main/descriptor.md).

Run `python tool.py example.json` (Python 3.10+). Exit 0 matches local descriptors, 1 identifies missing or inconsistent bytes, 2 rejects malformed envelopes; no registry, credentials or network.

SEN-OF-11-02; Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
