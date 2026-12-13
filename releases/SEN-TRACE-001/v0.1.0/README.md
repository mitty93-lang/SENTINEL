# SENTINEL Requirements Trace Matrix v0.1.0

Turn declared requirements, test outcomes and evidence IDs into a trace matrix for an independent reviewer. JSON indexes both directions. CSV emits one row per link and retains unmatched requirements and tests. A recorded failing outcome remains visible and is never inferred from missing evidence.

```sh
python tool.py example-export.json > matrix.json
python tool.py example-export.json --format csv > matrix.csv
python -m unittest -q
```

Use the sample JSON schema. IDs start with an ASCII letter and contain only letters, numbers, hyphens or underscores. Outcomes are `pass`, `fail` and `not_run`. Pass and fail require an opaque evidence ID; a test that has not run uses null. Missing or repeated link targets are errors. The JSON output includes the exact input's SHA-256. Limits: 4 MiB, 5,000 requirements, 10,000 tests and 50,000 links. Python 3.10+ standard library. This tool does not execute tests, authenticate evidence or assess compliance.

Capability SEN-CY-22-02. [Design provenance](PROVENANCE.md) · [Tests](TEST-RESULTS.txt).

Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC. Engineering assistance: Clueweld (ChatGPT). License: LicenseRef-NULLIFY-Attribution-1.0.
