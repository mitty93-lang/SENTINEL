# SENTINEL Editorial Briefing Studio v0.2.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

**SEN-BRIEFPAGE-001 / SEN-CY-23-03 — Report generation.** A self-contained local fictional editorial and administrative briefing workspace. It records successive document-review status packets, displays the original native counts with unassessed work explicitly differentiated from not-applicable decisions, compares edition-to-edition aggregate changes, and produces exact reproducible summary or detailed report packages. Summary export deliberately omits individual check labels, identifiers and evidence references; detailed export is a distinct explicit scope and receipt. No live test, device interaction, surveillance, network activity, credentials, real target/identity information, external distribution or enforcement. Use only fictional or presentation-approved owner-supplied document metadata. The studio does not execute checks or adjudicate evidence.

## Setup and end-to-end demonstration

Python 3.10 or newer with standard-library SQLite. Extract the package into a private writable directory. No web server, account, credentials, network or dependencies. From the extracted directory:

    python -B -m unittest -v test_studio
    (cd legacy && python -B -m unittest -v)
    python demo.py demo-output

On Windows use py -3 if appropriate and change into legacy for the original suite. The demo invokes the actual CLI for each action, creates a new local SQLite database, exact pinned actions and four reviewed-scope report archives. It verifies every archive by exact byte reconstruction; choose a new folder for another demonstration.

The fictional book draft contains four declared planned checks. One is Met, one Needs follow-up, one explicitly Not applicable, and one Unassessed (no outcome was supplied). In the next revision, the index is reported met and captions have a recorded follow-up. The second summary shows two Met, one Needs follow-up, one Not applicable, zero Unassessed. The comparative report records the +1/-1 total change and per-area differences. The first version remains separately readable and exportable even after a newer revision. Each version has both summary-only and detailed report packages; compare briefing.html, report.json and summary.csv to see which fields are included. The original native HTML renderer's table and print rules are preserved.

## Manual actions

All commands use `python studio.py DATABASE ACTION action.json` except init. Exit 0 means the command succeeded, not that all document checks are complete. Exit 2 means rejected invalid input, stale expected revision, mismatched scope/receipt, bad local state or existing output. Successful actions print JSON.

- init: `python studio.py private.sqlite init`. Creates a new local database with private permissions on supported platforms, refuses overwrite.
- create: {"project":"book"}. Creates an empty unique project.
- list: {}. Returns project IDs and verified head counts.
- ingest: {"project":"book","source":"draft.json","sha256":"EXACT_HASH","expected_revision":0}. Imports exact file bytes, assigns revision 1 and native count summary. For the next revision provide its own digest and expected_revision 1. Repeating current bytes or supplying an old revision rejects. Older material may be purposefully restored as new revision after a different version; it never rewrites history.
- summary: {"project":"book"}. Lists latest head, durable inventory digest and all revision-level safe summaries.
- show: {"project":"book","revision":2,"view":"summary","previous":1}. Returns selected revision, exact summary-only report metadata, optional earlier comparison and scope-specific receipt SHA-256. Detail mode includes the complete declared original input packet. previous is null/omitted for standalone report and must be earlier than revision.
- export: {"project":"book","revision":2,"view":"summary","previous":1,"expected_receipt_sha256":"COPY_FROM_SHOW","output":"briefing.zip"}. Explicit view, optional previous (null if none) and exact receipt required. Output path must be new. A summary receipt cannot be reused for a detail export, nor vice versa.
- verify: {"project":"book","revision":2,"view":"summary","previous":1,"expected_receipt_sha256":"COPY_FROM_SHOW","archive":"briefing.zip"}. Recreates exact report bytes and verifies received archive without extracting arbitrary archive content.

Calculate the exact input SHA-256 with `python -c "import hashlib,pathlib; print(hashlib.sha256(pathlib.Path('draft.json').read_bytes()).hexdigest())"`. The pins refer to the full original bytes, not only their parsed values. demo.py writes all the real action JSON objects for both scopes and both editions, so they can be inspected as examples.

## Architecture, input contract and report semantics

    explicitly selected local JSON and independent digest
        -> unchanged original BriefPage native reconciliation
        -> immutable source revision + derived exact per-area counts
        -> durable project head/digest over ordered revision inventory
        -> deliberate summary or detail view, optional earlier count comparison
        -> original native self-contained static HTML + JSON/CSV + manifest
        -> exact receipt reconstruction and archive comparison

Source JSON follows original schema integer 1 with fields title, checks, outcomes. Each check has id, area, label; outcome has check, state, evidence. IDs are opaque 1–64 lowercase ASCII letters/digits/underscore/hyphen starting alphanumeric. Title limit 100 characters, area 64, label 160. Empty labels, control/formatting characters, duplicate declarations and duplicate/unknown check outcomes reject in the original native engine. Area labels starting with formula-like =, +, -, @ after leading whitespace are refused before CSV generation. New studio bounds: 256 KiB source/action input, 500 checks/outcomes, up to 10,000 revisions per project. Inputs are explicit regular files; symlink paths, duplicate JSON fields and nonfinite constants reject.

State pass = Met, follow_up = Needs follow-up, not_applicable = explicit decision. A planned check without outcome is Unassessed; it never becomes not_applicable by default. Area and overall count deltas subtract earlier counts from current counts, preserving added/removed areas with zero counts on the absent side; they are aggregate changes rather than causal inference. Native HTML directly distinguishes these declared states and does not test them. The JSON comparative receipt includes earlier safe summary plus delta if requested; the HTML and CSV remain current-edition views (use JSON to inspect comparison details).

SQLite has a singleton committed workspace inventory seal over ordered project IDs, head revisions and per-project inventory digests. All operations, including create and reads on another project, validate this seal and check SQLite foreign-key/orphan consistency before proceeding. Creation and ingestion update the seal in the same transaction as their underlying changes; a missing project row (with or without its snapshots) rejects rather than silently reattaching or reusing that identity. Individual projects retain durable head and ordered inventory hash; snapshot rows contain exact source bytes, source digest and canonical summary bytes. A new ingest checks existing revision history and appends the new snapshot and updated head/inventory in a single local transaction. All reads and writes, including list and summary, validate persisted order, BLOB types, source/summary digests and actual recomputed native values. Deleted latest versions or corrupted inventory prevent reuse. Old schemas without the project and workspace seals are rejected. These are internal consistency checks, not signatures or tamper-proof storage. A privileged actor who rewrites all records and matching hashes coherently or restores an entire older database can defeat local-only consistency validation; retain independently controlled backup hashes if required. Stop all writers before copying the database.

## Summary scope versus detailed scope

Both report scopes contain title, area labels, source SHA-256 and counts. Summary scope omits the full original declared packet, check IDs, check display labels and evidence references across report.json, briefing.html and summary.csv. Count comparisons also use only safe summary metadata. Use presentation-approved title and area labels; summary is not a universal anonymizer because user-entered labels could themselves disclose information. Details are included only in an explicitly selected detail report; its receipt differs from summary. No archive is sent anywhere. The detail report includes full packet metadata, never actual document content or underlying evidence.

Every archive contains briefing.html, report.json, summary.csv and exact SHA256SUMS. The native static HTML has escaped labels, no script, no external assets, and a restrictive content policy; graphical browser rendering is not separately qualified. The CSV carries counts with formula-like area labels refused. The SQLite database contains raw source metadata and is local private material. Keep it in a trusted writable folder and choose non-identifying labels. The original v0.1.0 command still functions separately with its native larger caps; its original fixtures are hypothetical examples, not real evidence.

## Verification, original rights and provenance

Original BriefPage v0.1.0 exact canonical artifact https://github.com/mitty93-lang/SENTINEL/blob/d0353a1e3c25d90f860d056982213ccef30a3e07/releases/SEN-BRIEFPAGE-001/SENTINEL-SEN-BRIEFPAGE-001-v0.1.0.zip ; SHA-256 5615bdec5e4c76468c6a9e5c30e9b9600e364d9a86e02704cda067254ea3972a. Entire original ZIP and extracted source, tests, license, notice and citation preserved unchanged. Manifest v0.2.337 records the actual catalog entry SEN-BRIEFPAGE-001 under SEN-CY-23-03 Report generation. This edition is a fictional document presentation workspace, distinct from Documentary Assessment Desk (typed scalar results and explicit dispositions), Editorial Trace Studio (requirement links), and Editorial Follow-up Studio (dated documentary follow-ups).

Fourteen integrated native tests and twelve original tests address view omission and scope-bound receipts, native exact HTML, count deltas, stale/wrong pins, duplicate JSON, unknown outcomes, formula-like area rejection, malformed storage, inventory corruption, deleted latest revision, missing entire project with or without orphan snapshots across all applicable CLI operations, unpinned workspace, separate projects, deterministic historical export and byte tamper rejection. The executable CLI demo proves both scopes over two guide editions. Verify the exact source manifest with `sha256sum -c SHA256SUMS`; rebuild the approved source with `python package.py NEW.zip`. The builder includes fixed source paths only, never generated review ZIPs or local databases. New and original first-party code use LicenseRef-NULLIFY-Attribution-1.0; preserve the exact included grant and original authorship.
