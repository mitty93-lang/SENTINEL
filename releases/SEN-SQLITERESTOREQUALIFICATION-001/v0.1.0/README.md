# SQLiteRestoreQualification — release v0.1.0
SEN-OF-11-03 cloud architecture assurance. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

Qualify a supplied standalone SQLite backup against an independently pinned intake packet, expected byte digest, required record fingerprints, and declared RTO/RPO chronology. The tool checks actual database bytes in a disposable, read-only SQLite copy and does not run supplied SQL. It distinguishes a missing snapshot, digest mismatch, malformed database, incomplete expected records, and matching required contents. Results contain only opaque owner labels, high-level reasons, and timings. No live restoration, remote access, mutable database or arbitrary schema contract is supported.

The example packets include genuine SQLite bytes produced by Python SQLite from synthetic benign records, not production data. Run `python -I restore_qualify.py complete.json --expected-packet-sha256 "$(sha256sum complete.json | cut -d' ' -f1)"`; for real qualification get the expected packet digest separately through an authorized owner channel. Embed only a standalone database in this schema: ordinary restore_records(record_id,body) with text IDs and BLOB bodies. Do not submit WAL-dependent files or arbitrary third-party databases. Elapsed values are declared drill chronology, not benchmark results. `sh verify.sh` runs complete, native incomplete, corrupt, missing and wrong-pin scenarios.

## Isolated materialization checkpoint 17:26:47 UTC
Run `python -I restore_copy.py complete.json --packet-sha256 PIN --workspace EXISTING_CONTROLLED_DIRECTORY --name recovered.sqlite`. Supply a trusted packet digest independently in real use. On success it creates the exact database bytes under a new unused basename. The workspace must be locally controlled, non-symlink and support exclusive hard links. No overwrite or cross-filesystem copy is attempted. Rejected/partial writes are removed, and an abruptly killed process may leave only a private staged directory. No supplied SQL or model code is executed.

Local monotonic copy-and-verify nanoseconds are measured separately from declared incident RTO/RPO. The measured interval covers disposable copy, flush/fsync and validation, excluding final name binding. It is not a live restore SLA, crash-durable publish guarantee or evidence of user production recovery. Synthetic records are encoded in real SQLite bytes. Final release still requires separately authorized genuine run evidence.

## 17:40 UTC independent public-data local qualification
The exact USGS RDB capture is included as public-domain USGS source data (station 01646500, daily mean discharge in ft³/s, Dec. 1–31, 2024). `USGS-SHA256` records its exact digest. `sh verify_public.sh` imports actual records into SQLite, uses its native backup API to create a standalone SQLite backup, verifies an exclusive restored copy, and independently extracts and compares every public date/reading and whole-file digest. It also makes a real incomplete SQLite copy with one row absent and verifies it is held. The previous interruption, integrity, no-overwrite and missing tests are unchanged. The three UTC values in the packet are declared example drill timing, not USGS incident data; the program separately reports its measured local copy+verification times.

USGS station: https://waterdata.usgs.gov/monitoring-location/USGS-01646500/
Rights: https://www.usgs.gov/faqs/are-usgs-reportspublications-copyrighted
Source: https://waterservices.usgs.gov/nwis/dv/?format=rdb&sites=01646500&startDT=2024-12-01&endDT=2024-12-31&parameterCd=00060&siteStatus=all
The USGS export is not a preexisting production SQLite backup. This qualifies the specifically bounded local recovery variant and does not establish service-wide recovery capability or actual incident RTO/RPO.

## Released scope v0.1.0
This release qualifies only the owner-pinned, local, isolated SQLite recovery workflow against imported USGS data. It does not qualify any cloud service or production recovery process. Requires Python 3.11+, standard-library SQLite with serialize support, and a local filesystem supporting hard links. For the full reference check, run `sh verify_public.sh` and `python -m unittest -q` after unpacking. `sha256sum -c SHA256SUMS` verifies exact source and fixture contents. Data rights are separate from the original software license; see PROVENANCE.md.
