# SENTINEL Classroom Editions Studio v0.2.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC

A standalone offline tool for preparing, revising and reproducing a fictional language worksheet edition. Select eight built-in ordinary spelling, punctuation, spacing and sentence exercises, choose a layout, save a classroom edition, and generate a print-ready learner packet or separate teacher answer packet. Keep the exact earlier edition available after changes; verify and restore an approved recipient copy. No real pupil data, user-provided texts, classroom roster, real organization, external service or assessment of people is accepted.

## Catalog relationship

SENTINEL SEN-KIT-001 / SEN-CY-05-04: reproduce exact passive materials used in a classroom exercise. Original canonical manifest v0.2.339 at commit 9659d0b21e62ea4482e8ed129b020c1e898e5fba identifies the previous v0.1.0 passive materials capture/restore release (artifact commit 456e3159e7a9b1718b8dae7eeb749c834efe8570, package SHA256 bbf514179980c30c152d6d44d51d0f9a6a79ffe9d46abdaf9054a1c40db7e6a2). This product is a standalone fictional language packet authoring workflow, sharing only the passive classroom-material reproducibility objective. It does not reuse or include the original runnable capture/restore system. Earlier releases remain immutable.

Distinct from earlier Documentary Assessment, Editorial Trace, Follow-up, Briefing and Capacity products: the new workflow creates fixed ordinary language exercises and role-separated printable packets, versions a selected worksheet edition and verifies historical recipient material. No assessment verdicts, trace matrices, scheduling, capacity/optimization, operational review or real document ingestion.

## Requirements and install

Python 3.10+ standard library. Extract the source ZIP to a fresh folder. Verify the package SHA-256 against the separate receipt and the manifest within:

    sha256sum -c SHA256SUMS
    python -B -m unittest -v test_studio

On Windows use py -3 and Get-FileHash. All files remain local. No external services, network, accounts, credentials, third-party packages, device interactions or arbitrary file scanning.

## Start-to-finish workflow

Run from the extracted directory.

    python studio.py --workspace classroom.json init
    python studio.py --workspace classroom.json add classroom-blue --expected 0 --edition example.json
    python studio.py --workspace classroom.json list
    python studio.py --workspace classroom.json show classroom-blue --revision 1
    python studio.py --workspace classroom.json export classroom-blue --revision 1 --role learner --out learner.zip
    python studio.py --workspace classroom.json export classroom-blue --revision 1 --role teacher --out teacher.zip
    python studio.py --workspace classroom.json verify classroom-blue --revision 1 --role learner --archive learner.zip
    python studio.py --workspace classroom.json restore classroom-blue --revision 1 --role learner --archive learner.zip --out recipient
    python studio.py --workspace classroom.json add classroom-blue --expected 1 --edition revised.json
    python studio.py --workspace classroom.json history classroom-blue

Open recipient/packet.html in an ordinary local browser and print. It includes prompts and blank response spaces, never the teacher answers. Keep teacher.zip separate; to verify or restore its answer packet, use --role teacher and its own fresh destination. The tool cannot send or publish files.

For a second classroom, add classroom-green with --expected 0. For replay of an earlier edition, use its explicit revision (e.g. 1 even when current is 2). Exported bytes are exactly reproducible for a pinned classroom, revision and role.

## Edition format

Two fields only:

    {"worksheets":["capitalization","punctuation","spacing","ordering"],"layout":"spacious"}

The valid fixed IDs are capitalization, punctuation, spacing, ordering, plural, spelling, quotation, agreement. Choose 1–8 unique entries in the intended worksheet order. Layout compact reduces margin; spacious leaves more room for handwritten answers. No additional keys or free-text fields. All exercise prompts and answers are original fixed fictional language content included in studio.py. Classroom identifier must be classroom- followed by 1–24 lowercase alphanumeric/hyphen characters. Use fictional labels only.

## Workspace and integrity

The workspace is a canonical UTF-8 JSON document sealed with SHA-256 over the complete project inventory. Each classroom has a consecutive immutable revision chain, previous-record hash and exact edition digest. Each mutation requires expected revision and refuses overwrites/stale writes or identical editions. A single-writer exclusive lock prevents concurrent writes; atomic replacement occurs after full validation. The workspace supports 32 fictional classrooms, 50 revisions each, 2 MiB total. Reopening, historical viewing, adding, export, verification and restoration first validate all workspace inventory and revision chain data. Invalid or noncanonical workspace, duplicate fields or missing seals fail with exit 2. On interruption, inspect whether the previous process has stopped before removing only its stale workspace.lock. Never remove an active lock.

The seal detects accidental corruption, truncation, project deletion and unpinned edits of an existing workspace. It is not a signature or independent authenticity guarantee: someone who rewrites the entire file and computes a new seal can alter it. Keep separately trusted backup digests; deleting the entire workspace and deliberately initializing a new one starts a distinct workspace rather than recovering history. Local outputs are owner-only where OS permissions support it. Use an ordinary private local directory; no hostile concurrent filesystem changes are qualified.

The packet is deterministic ZIP with exactly packet.html, receipt.json, SHA256SUMS. Learner and teacher roles have different bytes and pinned receipts. Verification compares exact bytes against the reconstructed edition; restoration reconstructs only those known files after exact archive match. It never unpacks arbitrary or executable archive contents. Existing paths are never overwritten. The recipient may retain the receipt alongside the printable document.

## Demonstration and tests

    python -B demo.py example-output
    python -B -m unittest -v test_studio
    python -B package.py ../SENTINEL-Classroom-Editions-Studio-v0.2.0.zip

Demo creates two classroom projects, two revisions of the first, distinct learner/teacher edition-1 archives and exact verified restored copies. Eleven tests validate multiple classrooms, ordered immutable revisions, stale and duplicate no-mutation, fixed vocabulary, separate role packets, historical reproduction, exact restore, workspace deletion and inner chain corruption, no-overwrite/lock, malformed UTF-8/JSON and actual CLI, all fixed exercises, and optimized-mode package allowlist/digest/symlink enforcement. No real student names or material, no security assessments or operational functionality. Printing is browser/local-printer dependent; source HTML and role separation verified, actual printer output not qualified.

## Rights and credit

First-party source and original fictional exercise text are under included LicenseRef-NULLIFY-Attribution-1.0. Preserve creator credit and the license. No third-party media, datasets, real records, external access or inherited runnable historical modules are bundled.
