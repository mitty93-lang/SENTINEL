# BoardLedger Firmware Metadata 0.1.0

BoardLedger gives hardware release teams an offline check of declared firmware package metadata against authorized board, revision and release-channel combinations. It compares recorded versions and digests and labels unknown combinations, expired support windows, and records dated after the review date. It does not load firmware images, discover or contact devices, verify digital signatures, flash hardware, or modify packages.

```sh
python -B tool.py example.json > metadata-review.json
python -B -m unittest discover -v
```

Python 3.10+ standard library. Exit 0 means all metadata matched, 1 means at least one row needs review, and 2 means invalid input. Output includes the SHA-256 of the exact input JSON.

Use a JSON object up to 8 MiB with integer schema 1, ISO review date on, 1–3,000 policy rows and 1–20,000 metadata rows. Every row has board, revision, and channel labels. Policy rows also declare minimum and maximum version (inclusive), sha256 and support_until (inclusive). Metadata rows also declare id, version, sha256 and issued. IDs and labels are up to 64 lowercase letters, digits, hyphens or underscores starting with a letter or digit. A version has three nonnegative decimal components with at most six digits each and no leading zeroes. Digests are 64 lowercase hexadecimal characters. Each metadata ID and each policy combination must be unique.

The report compares declarations with the supplied policy and does not prove the bytes or authenticity of a firmware artifact. The exact board/revision/channel policy must exist; no wildcard or fallback approval is used.

Catalogue: SEN-CY-12-01 Firmware metadata inspection. Created by Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. License: LicenseRef-NULLIFY-Attribution-1.0.
