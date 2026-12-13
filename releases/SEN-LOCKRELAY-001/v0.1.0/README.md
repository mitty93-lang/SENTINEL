# LockRelay 0.1.0

**Check what went into a Python release against what was approved.** LockRelay compares approved package versions and artifact hashes with a saved software bill of materials (SBOM). Missing libraries, unexpected libraries, shifted versions and unapproved artifact digests produce distinct findings. No package is downloaded, installed or imported.

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. SENTINEL catalogue SEN-CY-23-04, Release and dependency integrity.

```sh
python tool.py pins.json example-sbom.json > release-review.json
```

Use Python 3.10 or newer. The sample has two approved artifact hashes; the SBOM records one actual artifact and passes. A component may list multiple SHA-256 hashes, but every supplied SHA-256 must be approved. A different hash algorithm alone does not satisfy the policy.

Supply a `schema`-1 JSON pin list as in the example and a saved flat CycloneDX JSON 1.5 or 1.6 document. Every component must be a Python library with an unqualified `pkg:pypi/name@version` URL matching its name and version. Names follow Python's case and punctuation normalization. Versions are compared as exact text; ensure your representations of versions agree. Each normalized name may occur once per input. Supply independently approved full artifact hashes and check that the SBOM tool calculated those hashes for the same kind of artifact. The tool checks only the top-level flat component list: nested component inventories, mixed ecosystems, qualified package URLs, dependency graph verification and runtime discovery are outside this format. It does not establish that the inspected artifacts really have those hashes, validate the SBOM signature, or establish absence of vulnerabilities.

Exit 0 matches the supplied records; 1 returns review findings; 2 rejects malformed or unsupported input. Reports include the SHA-256 of each input and omit per-artifact digests. Limits: 20,000 pins/components and 8 MiB per input.

References: [Python package name normalization](https://packaging.python.org/en/latest/specifications/name-normalization/) and [CycloneDX 1.6 JSON specification](https://cyclonedx.org/docs/1.6/json/).
