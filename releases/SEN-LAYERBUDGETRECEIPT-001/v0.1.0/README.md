# LayerBudgetReceipt v0.1.0

Review saved OCI layer descriptor sizes against a per-image and release-union budget. Counts a repeated digest once in each image or union and rejects contradictory sizes for the same digest within the same release group. It reports projected content bytes only.

Run `python -I tool.py example.json` with Python 3.10+. Supply the bundled JSON shape with saved layer descriptors reduced to lowercase SHA-256 digest and size, and explicit limits. The two sample images total 1,000 and 800 bytes separately but share a 600-byte layer, making the union 1,200 bytes. Reducing the union ceiling to 1,199 triggers review. Exit 0 within limits, 1 review, 2 invalid.

The tool neither opens nor fetches OCI artifacts, verifies blob integrity, nor predicts registry charges, transfer overhead or decompressed sizes. [OCI content descriptors](https://github.com/opencontainers/image-spec/blob/main/descriptor.md). Catalogue SEN-OF-11-02, container security review extension. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
