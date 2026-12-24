# SENTINEL Documentary Assessment Desk v0.2.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

**SEN-AUDIT-001 — Assessment reporting.** Complete local application for managing repeated reviews of declared documentary observations. Its original native findings engine separates passed, failed, missing and incompatible evidence values. This edition adds multiple persistent cases, exact pinned observation versions, explicit revision-specific review dispositions, repeatable evidence history, and redacted JSON/CSV/printable HTML review packages. Intended for owner-controlled fictional or authorized documentary material only. No device discovery, network access, vulnerability assessment, credential processing, or active tests. It does not establish that declared evidence is true or independently authenticate reviewers.

## Installation and full guided demonstration

Python 3.10+ with standard-library SQLite. Extract the source ZIP into a new writable folder. No dependencies, account, web server or administrator rights. From that folder run:

    python -B -m unittest -v test_desk
    (cd legacy && python -B -m unittest -v)
    python demo.py classroom-demo

On Windows substitute py -3 and run the legacy test command after changing into the legacy directory. The demonstration runs actual CLI subprocesses; it creates a new folder, a local SQLite database, the action JSON files, and two reviewed report ZIPs. It will not overwrite earlier results. The first revision represents a fictional editorial draft: one passed item, one failed comparison, one missing observation and one type mismatch. All four findings receive explicit dispositions; the report still identifies the three gaps. The next revision supplies corrected fictional observations, yielding four passes. Older reports remain exact historical records and previous reviews stay tied to their own revision. The second revision requires its own review actions.

Extract either report ZIP and open report.html in a browser or print it. The current review CSV lists control and evidence identifiers, findings, and dispositions only. JSON contains all revision summaries, policy/source digests and per-revision review-history digest. Underlying observations, expected values and reviewer reasons are intentionally excluded from exports. Use opaque non-sensitive identifiers, not names or confidential metadata. Hashes bind bytes for reproducibility; do not treat hashes of low-entropy data as anonymization.

## Command reference

All commands use `python desk.py DATABASE COMMAND ACTION.json`, except init. JSON action files must contain the exact supported keywords. Exit 0 means action succeeded, 2 means rejected input or inconsistent state. Any finding gaps remain explicit; completion of review is not proof that everything passed.

- init: `python desk.py private.sqlite init`. Creates a fresh private local SQLite database; no existing file is overwritten.
- create: {"case":"fictional-book","policy":"policy.json","sha256":"EXACT_HASH"}. Adds one immutable declared policy to a new case.
- submit: {"case":"fictional-book","observations":"draft.json","sha256":"EXACT_HASH","expected_revision":0}. First revision 1, each successful new version increments it. Repeat current bytes reject; new revision invalidates current review completion but preserves earlier versions.
- review: {"case":"fictional-book","revision":1,"control":"DOC-01","decision":"confirmed","reason":"fictional editorial review","expected_sequence":0}. Current revision only. confirmed records a passed finding; recorded_gap records a failed, missing or mismatched finding. The first decision for each control has expected_sequence 0; revisions to review use the most recent sequence. Reasons stay in the local database. A gap is never represented as a pass.
- show: {"case":"fictional-book"} returns redacted immutable revision summaries, current sequence numbers, readiness states and exact receipt hash.
- list: {} gives all case IDs and revision counts.
- export: {"case":"fictional-book","output":"review.zip","expected_receipt_sha256":"COPY_FROM_SHOW"}. Requires explicit review for every current finding and the exact current receipt; creates new ZIP only.
- verify: {"case":"fictional-book","archive":"review.zip","expected_receipt_sha256":"COPY_FROM_SHOW"}. Recomputes the exact currently reviewed archive and compares bytes without extracting input. Earlier exports remain independently checksum-verifiable but this command requires the current revision.

A source pin must be lower-case 64-character SHA-256. Calculate it with `python -c "import hashlib,pathlib; print(hashlib.sha256(pathlib.Path('policy.json').read_bytes()).hexdigest())"` for each input. Save action JSON files separately. The sample demo generates them and is an executable walkthrough of every action.

## Architecture and model

    explicit local JSON files -> original typed scalar evaluate()
                               -> immutable policy and observation revision
                               -> explicit per-control disposition history
                               -> read-only redacted report
                               -> deterministic ZIP + exact re-verification

Policy: list of 1–100 rules with id, evidence, op, expected. Native operations eq, min, max compare typed scalars; observations map declared keys to finite scalar values. IDs: 1–64 ASCII alphanumeric, underscore, dot or hyphen, beginning alphanumeric. No real target or device identifiers are needed. Each input is at most 256 KiB; observation object at most 100 keys, text scalar at most 512 characters, integer magnitude at most 1e9. Duplicate JSON fields and nonfinite constants reject. Input paths must be explicit regular local files, no symlinks; input bytes must match the supplied independent pin. Threshold comparison and report semantics are exactly those in the preserved native engine.

SQLite tables: cases (immutable policy bytes and digest); snapshots (case/revision, immutable declared observation bytes/digest, canonical native findings); reviews (case/revision/control/sequence, disposition, local reason). All changes use local transactions and compare expected revisions/sequences. The current report recomputes all stored snapshots and validates review sequence, group membership and disposition against the actual native result. Invalid history prevents reporting or new approvals. These are local consistency checks, not signatures or tamper-proof storage.

The generated report packages contain report.json, findings.csv, report.html and SHA256SUMS. No raw evidence, expected values or reasons are in the report package. Source inputs and reasons remain private SQLite data. Keep the database inside your controlled folder, protect backups, stop writers before copying. Verify the retained original source and report hashes before comparing. No cloud data collection, external recipients or network transfers are implemented. The app has no authentication or multiuser deployment. The HTML file is static with escaped identifiers; graphical rendering was not separately exercised.

## Qualification and lineage

The original SENTINEL Local Assessment Findings v0.1.0 artifact is preserved byte-for-byte in the nested ZIP and extracted namespace. Original canonical link: https://github.com/mitty93-lang/SENTINEL/blob/654749f5086ca11c3af120e0a02379982895a590/releases/SEN-AUDIT-001/SENTINEL-SEN-AUDIT-001-v0.1.0.zip ; SHA-256 c503d8cb377ab6baea97854c14c2553cc1d93069ddb953933bf59083673145a7. Canonical catalogue version manifest-v0.2.334.json includes SEN-AUDIT-001. Original source tests use synthetic fixtures only; this new example is fictional editorial material. Original credits, LICENSE, NOTICE, CITATION and full source preserved.

Nine integrated native tests cover both revisions, all four native finding states, receipt re-verification, immutable source pins, stale revisions, disallowed disposition, no overwrite, duplicate JSON, archive tampering, state corruption and distinct cases. Seven original native tests pass unchanged. Run `sha256sum -c SHA256SUMS` and `python package.py NEW.zip` to build the exact approved source set. LicenseRef-NULLIFY-Attribution-1.0: Adam Joseph Rivers, Synthicsoft Labs LLC. Preserve the included attribution license and original credit.

