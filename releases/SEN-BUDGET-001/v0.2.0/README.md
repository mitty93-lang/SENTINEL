# SENTINEL Editorial Capacity Studio v0.2.0 — Classroom Token Worksheet

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

A small local abstract classroom worksheet about enumerating subsets of fictional proofreading cells. A cell costs a small integer number of toy tokens; some cells are fixed members. For each supplied toy token total, the workbook lists **every** subset satisfying the stated arithmetic constraint. No subset is ranked, scored, optimized, assigned or recommended. The learner can record which sample token total they wish to inspect, keep revisions of the worksheet and export a reproducible evidence package.

The existing SEN-BUDGET-001 historical catalog record inspired the bounded subset exercise. This is a separately implemented educational-only worksheet. The old runnable archive, software, original examples and generic planner are **not** included in this edition. Its own prior canonical record remains unchanged. No real task identifiers, actual staffing, money, operational data, scheduling or plan optimization, security, devices, credentials, surveillance, targets or network functions are supported. All included material is fictional and restricted to toy integers.

## Run the complete classroom demo

Python 3.10+ with standard-library SQLite, no third-party dependencies, account, web server or network. Unpack into a private writable folder:

    python -B -m unittest -v test_studio
    python demo.py demo-output

Windows: use py -3 in place of python if needed. The demo runs actual CLI subprocesses, creates a brand-new local SQLite worksheet library, source-pinned action JSON, and two exact report archives. The first worksheet uses a fixed cell costing two tokens, plus three optional cells. Totals are 1, 3, 5, 8. The one-token case has zero possible subsets. The other cases list every eligible subset, including the fixed-only subset. The second worksheet adds fictional proofread-e and revises the example totals to 2, 4, 6, 9. Learners select a sample total of 5 or 6 respectively, without selecting or ranking individual subsets. Earlier worksheet archives remain unchanged. The demo verifies each package exactly by rebuilding from its saved worksheet revision.

Extract a report archive and open report.html to view the count of subsets for each toy total. report.json contains every subset as explicit cell identifiers and token sums. scenarios.csv provides exact counts and recorded example selection. No export is sent elsewhere, and there is no activity other than local file processing.

## Action reference

All commands use `python studio.py DATABASE COMMAND action.json`, except init. Exit 0 means success, even if a token total has no eligible subsets; exit 2 rejects invalid input, stale expected revision/choice, corruption, wrong receipt or existing output file.

- init: `python studio.py worksheet.sqlite init` creates a fresh private local database.
- create: {"project":"classroom-book"}. Valid project IDs begin classroom- and contain a short lowercase alphanumeric/underscore/hyphen suffix.
- list: {} lists verified classroom worksheet IDs and revision heads.
- ingest: {"project":"classroom-book","source":"example.json","sha256":"EXACT_HASH","expected_revision":0}. Imports exact toy worksheet as revision 1. For revised.json use its own independent digest and expected_revision 1. Duplicate current bytes and stale revisions reject.
- show: {"project":"classroom-book","revision":1} computes every eligible subset and gives exact source pin, optional selected example total, history, and receipt SHA-256.
- summary: {"project":"classroom-book"} lists retained revision fingerprints and recorded example totals.
- choose: {"project":"classroom-book","revision":1,"budget_tokens":5,"reason":"classroom-choice","expected_sequence":0}. Merely records the chosen sample total, which must exist and have at least one eligible subset. The only permitted reason codes are classroom-choice and classroom-revised. It never executes or assigns anything.
- export: {"project":"classroom-book","revision":1,"expected_receipt_sha256":"COPY_FROM_SHOW","output":"worksheet.zip"}. Creates exact report archive at a fresh path. Selection of a sample total is optional.
- verify: {"project":"classroom-book","revision":1,"expected_receipt_sha256":"COPY_FROM_SHOW","archive":"worksheet.zip"}. Reconstructs exact eligible subsets and compares ZIP bytes; does not extract arbitrary supplied archives.

Compute source SHA-256 using `python -c "import hashlib,pathlib; print(hashlib.sha256(pathlib.Path('example.json').read_bytes()).hexdigest())"`. demo.py generates the real JSON action files and exercises both revisions. The source pin refers to exact bytes, not merely parsed JSON.

## Exact arithmetic and restricted input

Source has schema sentinel.classroom-token-worksheet.v1, budgets (1–5 distinct integer totals 0–12) and cells (1–6 fixed fictional IDs proofread-a through proofread-f). Each cell includes exactly id, tokens (integer 1–4), fixed (Boolean). Unknown fields, custom real-purpose labels, minutes, scores, benefits or risk inputs reject. The worksheet computes combinations of optional cells and always includes the fixed cells. For each toy total the result contains all combinations whose integer token sum is at most that number. Sorting is by numeric sum and literal cell IDs only for reproducible presentation; it is not a ranking or recommendation. Zero eligible subsets is an explicit result, not an input error. No optimization objective or preference weight exists. Inputs bounded to 256 KiB, exact JSON duplicate fields/nonfinite values reject. Input paths must be explicit regular files, no symlinks.

    tiny toy token worksheet -> exact combinatorial enumeration
         -> immutable local worksheet revision & result digest
         -> optional explicit example-total notation
         -> exact JSON, CSV and static HTML
         -> deterministic ZIP and byte verification

SQLite projects retain a committed head and inventory hash over ordered worksheet revisions, including exact source and result hashes and choice-sequence head/pin. A global workspace seal binds project IDs, heads and inventories. New revisions/choices and seals update atomically. All operations validate global workspace integrity and orphan records; requested project history validates storage types, original source bytes, freshly recomputed subsets and recorded example choices. Deleted latest source or choice, missing project row, malformed BLOB or wrong hash rejects. Older unpinned schemas are not silently migrated. These are local consistency checks, not signatures; a privileged actor modifying all records and matching seals coherently, or restoring the whole database, can defeat local-only checks. Retain independent backup checksums where relevant. Keep databases private, stop writers before copying backups, and use only fictional input.

## Package and verification

Every report archive includes report.json (all subset combinations for each toy total and optional sample choice), scenarios.csv (summary counts), report.html (escaped static summary) and SHA256SUMS. Existing output paths are not overwritten. No real resource or operational data, personnel or task assignments exist in this worksheet. A graphical browser inspection is not claimed; the local static output is generated and tested. To retry a rejected command, inspect summary, the exact worksheet pin and required sequence; ensure all values match the restricted toy input contract.

Twelve integrated native tests cover exact independent exhaustive binary-mask oracle against every subset of both example worksheets, reject prohibited generic-purpose fields and identifiers, stale choices/receipts, duplicate totals/JSON, exact historical export/replay, tampered storage and deleted project/revision/choice histories, malformed database and unpinned schema. The actual CLI demo performs both worksheet editions and exact export verification. Verify fixed source manifest via `sha256sum -c SHA256SUMS`; reproduce exact source archive via `python package.py NEW.zip`. The packager reads only listed source files, never local databases or saved reports.

## Provenance and rights

Historical catalog ID SEN-BUDGET-001/SEN-CY-20-04 is recorded in manifest v0.2.338. Original public artifact SHA-256 aac942ac7ad45fe6c4e75364702345576436d62596a28d110debea14a1bd3500, commit e5caa8a3fdd7ac4092e2a397b236e6037fa4ae10, is unchanged on its original canonical historical record. The old runnable original and source/examples are not distributed here. This standalone abstract worksheet reimplements a tiny enumeration for fictional proofreading tokens and does not implement the original generic planner or rankings. It is distinct from prior Documentary Assessment, Editorial Trace, Editorial Follow-up and Editorial Briefing workflows. New first-party work uses LicenseRef-NULLIFY-Attribution-1.0, exact included grant. Credit Adam Joseph Rivers, Synthicsoft Labs LLC.

