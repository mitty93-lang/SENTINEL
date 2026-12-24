# SENTINEL Editorial Trace Studio v0.2.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

**SEN-TRACE-001 / SEN-CY-22-02 — requirements trace matrix.** This local documentary product lets writers, editors and educators preserve successive requirement-to-review-reference matrices for a fictional document edition. It highlights changes in requirements, recorded review outcomes and the links between them, and produces a portable comparison with both directions represented. It does not run tests, authenticate reviewers or validate a real system. No device access, network integration, security testing, personal identifiers, credentials, surveillance or enforcement functionality. Use fictional or legitimately owned non-sensitive document-planning records. The included example concerns a made-up book's title, index, captions and credits.

## Installation and complete example

Python 3.10+ with standard library SQLite; no external dependencies, accounts or server. Extract ZIP into a writable private folder. In the extracted folder:

    python -B -m unittest -v test_studio
    (cd legacy && python -B -m unittest -v)
    python demo.py demo-output

Windows users may substitute py -3 and run the legacy test command after changing folders. The demo executes the actual CLI, saving the action JSON inputs, an independently pinned two-revision SQLite library, and a reviewed comparison ZIP into a fresh local folder. It checks the export by exact byte replay. A second run needs a different output directory.

The fictional draft has three requirements: title, index and captions. Title review records a pass, index review records a failure, and captions have no linked review. An unrelated extra note is recorded as not run. Revision 2 records the corrected index as passed under a new evidence reference, adds the credits requirement, removes the unrelated note and adds a not-run caption review. The report identifies this difference without converting not-run or unlinked entries into pass/fail. Open report.html from the extracted comparison ZIP to view the static print-friendly change summary. Review matrix.csv for the new edition links, including unmatched requirements/tests, and comparison.json for both complete bidirectional native matrices. No real test execution, cross-party transmission or document inspection is performed.

## Manual workflow: exact commands

All commands use `python studio.py DATABASE COMMAND ACTION.json`, except init. Create action files containing the object below for each command. Exit 0 means successful request; exit 2 means rejected. CLI prints JSON.

- init: `python studio.py library.sqlite init`. Creates a new local database with private mode on supported platforms; refuses an existing path.
- create: {"project":"BOOK"}. Creates a new library namespace. IDs are opaque ASCII identifiers, not personal names.
- ingest: {"project":"BOOK","source":"draft.json","sha256":"EXACT_SOURCE_HASH","expected_revision":0}. Adds immutable input bytes as revision 1 with exact pin. For revised.json, specify its own digest and expected_revision 1. An older expected revision or duplicate current bytes rejects. A return to genuinely older source bytes can be recorded as a later version.
- list: {} returns projects and revision counts.
- summary: {"project":"BOOK"} provides all version pins, predecessor digests, current head revision, ordered inventory SHA-256 and state summaries.
- show: {"project":"BOOK","revision":1} returns one complete historical native matrix and requirement states.
- compare: {"project":"BOOK","before":1,"after":2}. Returns both matrices, explicit additions/removals, test outcome/evidence changes, requirement state changes and the exact receipt SHA-256.
- export: {"project":"BOOK","before":1,"after":2,"expected_receipt_sha256":"COPY_FROM_COMPARE","output":"comparison.zip"}. Creates a new deterministic report package only. Existing files reject.
- verify: {"project":"BOOK","before":1,"after":2,"expected_receipt_sha256":"COPY_FROM_COMPARE","archive":"comparison.zip"}. Compares exact archived bytes against a fresh reproducible reconstruction, no input archive extraction.

To calculate a SHA-256 pin: `python -c "import hashlib,pathlib; print(hashlib.sha256(pathlib.Path('draft.json').read_bytes()).hexdigest())"`. Use the corresponding exact revised source bytes for the second version. The sample demo generates these action files and shows every operation in a reproducible sequence.

## Input contract and architecture

    explicit independently pinned local JSON
      -> preserved native trace matrix conversion
      -> immutable project revision with exact predecessor/source digest
      -> both indexes and declared outcome rollups
      -> comparison of two selected historical revisions
      -> deterministic JSON, CSV and static HTML ZIP
      -> exact reconstruction and archive byte comparison

The JSON input schema is sentinel.requirement-links.v1. It consists of requirements (unique array of opaque IDs), tests (unique entries containing id, outcome and evidence_id), links (unique requirement_id/test_id pairs referring to declared IDs). Each identifier starts with ASCII letter and contains 1–80 letters, numerals, underscore or hyphen. Pass or fail require a nonempty opaque evidence reference; not_run must have null evidence. Every requirement is retained even if it has no tests; unrelated tests remain visible. Source is bounded to 1 MiB, 500 requirements, 1,000 review entries, and 5,000 links, with the original native parser additionally validating shape, link targets, duplicate IDs and outcomes. Duplicate JSON keys, nonfinite constants, and symlink file paths are refused. The separate preserved v0.1.0 command remains available with its original limits.

Requirement state interpretation:
- no_test: no links to that requirement.
- has_failure: at least one linked declared fail, irrespective of other recorded outcomes.
- awaiting_evidence: no linked failure, but at least one linked not_run.
- all_recorded_pass: all linked declared outcomes pass.

These summaries are descriptive and do not establish completeness, truth or compliance; evidence IDs refer to records externally selected by the operator, not evidence contents. Passing all declared reviews does not claim all possible requirements are satisfied.

Comparison semantics: additions and removals are exact set differences, including both link ends; test outcome and evidence-reference changes are compared separately from link changes. Requirement state changes are reported for retained requirement identifiers. Exact raw SHA-256 binds each revision, not merely canonicalized JSON. A later revision does not alter an earlier comparison or its receipt. The SQLite database stores original input bytes and native matrices. Each project has a durable head revision and SHA-256 pin over the ordered inventory of revision numbers, source/predecessor digests and matrix digests. A new revision and the updated head/inventory pin commit in the same transaction. All reads and writes, including list and summary, recompute and validate sequence, predecessor digest, exact bytes, native matrix, head and ordered inventory. A deleted latest revision or mismatched pin is therefore rejected instead of permitting reuse of its revision number. Database state is local consistency evidence only, not an authenticating signature. A privileged actor who modifies all records and matching pins coherently or restores an older entire database can defeat local-only evidence; retain externally controlled backup hashes when that matters. The schema requires the durable head columns; unpinned earlier experimental databases are rejected, not migrated or silently accepted. Successful SQL inserts use an immediate transaction; stale revisions reject.

## Reports, data privacy and troubleshooting

A comparison ZIP has comparison.json (both snapshots, deltas, receipt hash, attribution), matrix.csv (new revision, exact native link rows including unmatched items), report.html (state table and escaped change summary), and SHA256SUMS (exact three file digests). The source documents and evidence contents are never included or loaded. Reports do contain supplied opaque identifiers and outcome/reference declarations. Choose non-sensitive IDs and do not enter personal data or actual credential material. The application operates on its explicitly provided regular files only; no external integration, no data acquisition or remote output. A private folder is necessary because the local SQLite database records full declared trace JSON. Stop writers before copying the database. Verify the source ZIP and retain the original input files if you need independent reproduction. The included static HTML has been generated and inspected through tests; separate browser graphical qualification is not claimed.

A failed ingest leaves its project history unchanged. To retry, inspect summary, choose the current expected_revision, and compute the new input hash. A wrong archive receipt or changed report package will fail verification. Use a new archive path if one already exists. The application has no editing, deletion or automatic data synchronization features. It is a single-user local documentary tool rather than enterprise integration.

## Verification and source rights

Thirteen integrated native tests cover both revisions, all four states, complete delta calculation, exact historical comparison after a later revision, duplicate fields, stale inputs, invalid links, corrupt lineage and matrix detection, deleted latest revision and wrong ordered inventory pin rejection without reuse, unpinned prior schema rejection, no overwrite, exact package verification and tamper rejection. Nine original tests pass unchanged. The native fixture contains hypothetical source IDs; the new book example has only invented editorial entries.

Original source: https://github.com/mitty93-lang/SENTINEL/blob/2a4d8e553d6d6f9060cf333a1ea173edd1bc327f/releases/SEN-TRACE-001/SENTINEL-SEN-TRACE-001-v0.1.0.zip ; exact upstream SHA-256 9f3bd0ad3da6b5c598f57e14164a06210217270e5c77b7c3c06867724f29e0fb. The nested original archive and extracted legacy code, test fixtures, notice and citation are preserved byte-for-byte. Catalogue manifest v0.2.335 records SEN-TRACE-001 under independent technical assurance and declared requirement/test evidence reference matrices. The distinct v0.2.0 workflow preserves revision history and compares documentary matrices, separate from Documentary Assessment Desk's typed scalar assessment and operator-review dispositions.

LicenseRef-NULLIFY-Attribution-1.0, exact included canonical grant. Preserve author credit, notices and previous rights. Verify manifest via `sha256sum -c SHA256SUMS` (or equivalent local checksum tool), and reproduce exact package with `python package.py NEW.zip`. This builder includes only the listed source files, never a local database or generated reports.
