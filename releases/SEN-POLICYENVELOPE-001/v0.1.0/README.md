# PolicyEnvelope Clerical Tool Policy 0.1.0

PolicyEnvelope compares declared benign clerical tools with approved policy profiles before the team signs off on the declarations. It checks whether the operation and data labels are allowed, whether required preview and human approval are declared, and whether declared record volume or retention exceeds the profile. No executable definitions, tools, agent conversations, or model calls are processed.

```sh
python -B tool.py example.json > policy-review.json
python -B -m unittest discover -v
```

Python 3.10+ standard library. Exit 0 means all declarations match their profiles, 1 means review is needed, and 2 means invalid input. Unused profiles are reported separately and do not fail the check.

Supply JSON, at most 8 MiB, with integer schema 1, 1–512 profiles and 1–20,000 declarations. Profiles have id, operations, classes, preview, approval, max_records and retention_days. Declarations have id, profile, operation, classes, preview, approval, max_records and retention_days. Approved clerical labels are summarize-text, classify-record, draft-note and extract-metadata. Class labels are public, internal and restricted. Preview and approval are literal booleans, max_records is 1–10,000, and retention_days is 0–365. IDs are 1–64 lowercase letters, digits, underscores or hyphens, starting with a letter or digit. A profile's true requirement cannot be weakened by a declaration.

Use it as a change review for saved administrative policy data. It does not enforce runtime behavior, infer authorization, or verify previews and approval records.

Catalogue: SEN-CY-15-01 Tool policy evaluation. Created by Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. License: LicenseRef-NULLIFY-Attribution-1.0.
