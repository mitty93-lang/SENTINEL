# SENTINEL Editorial Follow-up Studio v0.2.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

**SEN-RETESTDESK-001 / SEN-CY-22-03 — Retest management.** This edition is a local fictional editorial and administrative follow-up register. It records declared task revisions and already-performed documentary review outcomes without performing any reviews itself. A new document revision invalidates an earlier passing result for current-status reporting; a dated review summary preserves the prior result, overdue state, exclusions, same-time disagreements and late evidence. It supports separate local projects, durable append-only plan/result event history, historical reports, printable summaries and exact archive verification. No device or network operation, active security tooling, credentials, personal records, surveillance, enforcement, vulnerability information or actual target context is involved. The included book project and its review notes are entirely fictional.

## Installation and complete demonstration

Use Python 3.10+ with standard-library SQLite; no packages, network service, account or external integration. Extract the source ZIP in a writable private folder and run:

    python -B -m unittest -v test_studio
    (cd legacy && python -B -m unittest -v)
    python demo.py demo-output

On Windows use py -3 and switch into the legacy directory for those tests. The demo runs actual CLI subprocesses, creates a new local database with generated action JSON inputs, and produces three exact verified report ZIPs from the fictional book example. It refuses existing output folder names. The first report (sequence 4, December 6) has two overdue current revisions, including a caption task with an old pass that does not apply to the revised copy. Sequence 7 records a late caption pass and two conflicting same-second index records. Sequence 8 adds a later fictional passing index record, which resolves the current reported disagreement but does not alter earlier evidence. The final report (December 7) records both passing documentary outcomes, both late. These dates are authored fixtures, not real-world appointments or commitments.

Open report.html from the extracted report ZIP for the print-friendly status table. summary.csv supplies task status, revision, due time and flags. report.json retains the exact selected native input packet, excluded evidence references, latest records, all dates and receipt.

## Command and action reference

All commands use `python studio.py DATABASE COMMAND action.json` except init. A successful request prints JSON and returns exit 0 even when the documentary status signals review. Rejected input or inconsistent history gives exit 2. No output is automatically published.

- init: `python studio.py private.sqlite init`. Creates a new database; never replaces one.
- create: {"project":"book"}. Creates an empty local project with durable head/inventory.
- list: {}. Lists distinct project IDs and verified journal head counts.
- journal: {"project":"book"}. Returns ordered complete local event history, head count and inventory SHA-256.
- plan: {"project":"book","expected_sequence":0,"record":{"id":"caption-review","revision":"draft-1","changed_at":"2026-12-01T09:00:00Z","due_at":"2026-12-03T17:00:00Z"}}. Creates a new plan or appends a newer revision for an existing plan. New revision identifiers cannot be reused and change times must increase for that plan. The due time may equal but not precede its change time.
- record: {"project":"book","expected_sequence":1,"record":{"id":"old-pass","plan":"caption-review","revision":"draft-1","observed_at":"2026-12-02T12:00:00Z","outcome":"pass","evidence":"fictional-note-1"}}. Adds one already-recorded documentary result to an existing declared revision. Result IDs are unique. Outcome is pass, fail or inconclusive; evidence is only an opaque declared reference. No underlying record is acquired or processed.
- report: {"project":"book","sequence":4,"as_of":"2026-12-06T18:00:00Z"}. Replays the exact selected event prefix, derives its latest declared revision per task and applies original native date rules with an explicit cutoff. The result has a receipt SHA-256.
- export: {"project":"book","sequence":4,"as_of":"2026-12-06T18:00:00Z","expected_receipt_sha256":"COPY_FROM_REPORT","output":"follow-up.zip"}. Creates an exact ZIP only at a fresh path.
- verify: {"project":"book","sequence":4,"as_of":"2026-12-06T18:00:00Z","expected_receipt_sha256":"COPY_FROM_REPORT","archive":"follow-up.zip"}. Reconstructs exact bytes and compares them with the existing archive without extracting supplied archive content.

The demo creates the actual JSON action files with the correct sequence numbers and all required fields. Each new event advances the sequence by 1; read journal for the current sequence before revising. Reports can select any retained non-empty prefix and are independent of subsequent additions. The input cutoff is distinct from the event-prefix boundary: the prefix chooses which declared plan revision is present; as_of classifies those saved observations. To reproduce an earlier edition's plan, use the earlier prefix, not just an earlier cutoff.

## Architecture and chronology rules

    explicit fictional project and plan/revision records
       -> append-only ordered SQLite journal
       -> durable persisted head + SHA-256 inventory of complete canonical event sequence
       -> selected historical prefix + explicit UTC cutoff
       -> untouched native RetestDesk documentary date/revision reconciliation
       -> report JSON, CSV and static HTML
       -> deterministic ZIP + exact reconstruction verification

All project/task/revision/result/evidence IDs use 1–64 lowercase ASCII letters, digits, underscores or hyphens, beginning with an alphanumeric. All dates use full UTC YYYY-MM-DDTHH:MM:SSZ; invalid calendar values or offset spellings reject. Local action inputs are bounded to 256 KiB, the journal to 10,000 events, and identifiers to the preserved native grammar. Duplicate JSON fields and nonfinite constants reject. Local action files must be explicit regular files, not symlinks.

The last declared revision for each plan in the chosen event prefix governs; records on previous revisions, before or exactly at the change, or beyond the inclusive as-of cutoff are explicitly excluded. The latest eligible observation governs; agreeing latest records are preserved, differing outcomes at the same latest timestamp yield conflicting status. A pass can be recorded after the due date but remains flagged late. The due time is inclusive: not overdue until after it. No eligible record means awaiting or overdue rather than a failed review; future change is not_ready. A verified_record represents only that the declared eligible record says pass. It does not prove the underlying result, independently authenticate a reviewer, or certify compliance.

SQLite contains projects (head sequence and canonical inventory pin) and events (project, sequence, kind, exact canonical JSON body). Updates use immediate transactions: the new event and new inventory/head are committed together after full replay. Every read and write, including list and journal, validates canonical BLOB storage type and canonical JSON bytes before replay, persisted head and hash, event order, revision uniqueness, result references and field values. Malformed stored TEXT/BLOB rejects with exit 2 and no result or mutation. A deleted latest event or corrupted inventory cannot silently reuse a sequence. The application's local consistency checks are not signatures or tamper-proof storage: a privileged actor rewriting all records and matching pins, or restoring an entire older database, could defeat this local-only evidence. Preserve independently controlled backup hashes if required. Old schemas without persisted inventory are rejected; no silent migration. Stop all writers before making a local backup.

## Reports, privacy and troubleshooting

Reports include supplied opaque task/record/evidence identifiers, dates and declared outcomes; no document contents or personal data are acquired. Use fictional or non-sensitive administrative planning identifiers. Keep the database and exports in a user-controlled private local folder. There is no external task booking, email, calendar connection, external notification or delegation. Printing the generated static HTML is a local browser action; actual browser graphical qualification is not claimed.

The ZIP contains report.json, summary.csv, report.html and SHA256SUMS. It can be verified from the exact journal prefix and chosen cutoff; no new evidence is acquired. If an operation rejects, inspect current journal, select the correct sequence, verify that the desired plan revision was created and choose valid dates. A new plan revision does not erase or update historical records. A held export does not overwrite existing output. Choose a fresh filename or verify the existing one.

## Source lineage, tests, licensing

Original native RetestDesk v0.1.0 canonical artifact https://github.com/mitty93-lang/SENTINEL/blob/a435352d091ab59437c787f45a58c8731252f380/releases/SEN-RETESTDESK-001/SENTINEL-SEN-RETESTDESK-001-v0.1.0.zip ; exact SHA-256 5035f1577c40157e5e581eeb330f0e2dcf6a8c8831291839e8ad03b42035645b. All original source, notice, license, tests and synthetic fixture are preserved unchanged in the nested ZIP and legacy namespace. Manifest v0.2.336 has the actual catalog entry SEN-RETESTDESK-001 under SEN-CY-22-03. The new studio is a fictional editorial administration workflow, distinct from Documentary Assessment Desk (typed scalar findings and explicit disposition) and Editorial Trace Studio (requirement-link matrix differences). The original native engine is used without alteration purely to reconcile declared records and dates.

Thirteen integrated tests exercise current revision exclusions, late evidence, same-time conflict, later record and cutoff behavior, historical package exact replay, tamper detection, duplicate JSON, unknown revision references, stale/reused revision rejection, corrupt tail and inventory pin, unsupported DB schema, malformed persisted TEXT or noncanonical BLOB body across all seven applicable CLI operations (clean exit 2, no mutation/output), and separate projects. Twelve original tests pass unchanged. Verify all source files using `sha256sum -c SHA256SUMS`; rebuild fixed manifest source using `python package.py NEW.zip`. The source builder never includes workspace databases, private records or exports. Original and new first-party work retains LicenseRef-NULLIFY-Attribution-1.0; preserve the included attribution grant.

