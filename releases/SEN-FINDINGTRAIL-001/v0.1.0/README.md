# FindingTrail Finding Workflow 0.1.0

FindingTrail reconstructs redacted administrative control findings from saved event histories. It identifies self-approvals, attempts to close without independent approval, out-of-order workflow actions and unauthorized ownership transfers. A transfer or reopening resets the old approval. The report leaves invalid actions out of the reconstructed state but explains each by event ID.

```sh
python -B tool.py example.json > finding-review.json
python -B -m unittest discover -v
```

Python 3.10+ standard library. Exit 0 means no invalid transitions were recorded, 1 means review is required, and 2 means invalid input. A valid finding can remain open and still exit 0; this is a workflow consistency check, not a measure of resolved work.

Input is JSON up to 8 MiB with integer schema 1, ISO date as_of, 1–20,000 findings and up to 40,000 events. Each finding has id, created and owner. Each event has id, finding, date, seq (positive integer), kind, actor, and new_owner (label only for transfers; otherwise null). Labels are 1–64 lowercase letters, digits, underscores or hyphens starting with a letter or digit. Events are sorted by date and then seq, and duplicate sequence values on the same finding and date are invalid. Events after the cutoff are not used.

The owner marks an open finding ready; a differently labeled actor approves a ready finding; the owner can then close it. Only the owner transfers a nonclosed finding or reopens a closed finding. The tool does not authenticate identities, read finding details, verify remediation, or send anything externally.

Catalogue: SEN-CY-02-03 Finding management. Created by Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. License: LicenseRef-NULLIFY-Attribution-1.0.
