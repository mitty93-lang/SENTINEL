# MinuteBinder Exercise Evidence 0.1.0

MinuteBinder checks whether a discussion-only tabletop has the required documentary evidence for its review freeze. It evaluates declared document labels and digests against independent recorded witness observations. A document confirmed by its owner alone does not count. Same-date contradiction stays visible, and a later independent witness record can supersede that witness's own earlier record.

```sh
python -B tool.py example.json > evidence-review.json
python -B -m unittest discover -v
```

Python 3.10+ standard library. Exit 0 means all required evidence kinds are covered and every submitted document passed; 1 means missing coverage or a document issue; 2 means invalid input. The report records the exact input digest. The CLI does not open document files, recalculate their recorded digests, authenticate labels, simulate events, or contact participants or systems.

Provide JSON up to 8 MiB with schema (integer 1), starts, closes, cutoff (ISO calendar dates in ascending order, equality allowed), required, documents and witnesses. Each required row has kind and min_witnesses (1–20). Documents have id, kind, recorded, owner, sha256. Witnesses have id, document (document ID), reviewer, observed, sha256 and outcome (confirm or dispute). IDs and labels are 1–64 lowercase letters, digits, hyphens or underscores, starting with a letter or digit. The reported hash must be 64 lowercase hex digits. Document records must fall within the exercise dates; later witnesses can contribute up to and including the cutoff. One reviewer contributes at most one confirmation per document.

Catalogue: SEN-CY-04-04 Exercise evidence. Created by Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. License: LicenseRef-NULLIFY-Attribution-1.0.
