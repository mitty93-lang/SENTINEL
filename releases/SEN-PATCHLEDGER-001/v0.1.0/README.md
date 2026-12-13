# PatchLedger Patch Metadata Comparison 0.1.0

PatchLedger helps release reviewers compare two authorized package member manifests with an independently prepared change receipt. It detects unexpected additions, removals and replacements; checks that approved digest/size transitions match exactly; and flags approved changes that never landed.

```sh
python -B tool.py example.json > patch-review.json
python -B -m unittest discover -v
```

Python 3.10+ standard library. Exit 0 means all listed changes match approval, 1 means review is necessary, and 2 means invalid input. No packages, binary images, source diffs, external advisories or services are opened. The report refers to logical member IDs, not paths. This works on data from a separate authorized package integrity exporter and does not prove the validity of supplied records or the effectiveness of a patch.

Provide JSON up to 8 MiB with schema (integer 1), distinct prior_version and next_version labels, prior, next, and approved lists. Each before/after row has id and metadata (sha256 and bytes). Each approval has id, from, to, and receipt. In approved transitions use null for an absent side; both sides must differ. Digests are exactly 64 lowercase hex digits; byte counts are integers from zero through 9,007,199,254,740,991. The same recorded digest cannot carry different sizes. IDs are 1–64 lowercase letters, digits, hyphens or underscores starting with a letter or digit. There are at most 20,000 rows per section and no duplicate member IDs in any section.

Catalogue: SEN-CY-03-04 Patch comparison. Created by Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. License: LicenseRef-NULLIFY-Attribution-1.0.
