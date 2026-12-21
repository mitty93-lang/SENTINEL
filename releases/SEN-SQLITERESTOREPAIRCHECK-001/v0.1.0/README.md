# SENTINEL SQLite Restore Pair Check

Check whether a saved SQLite recovery file contains the required observation-to-station links. It detects wrong links even when both the observation and station still exist. It separately reports missing observations, missing required stations, and the count of orphan observations.

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

## Run

Use Python 3.11+ with SQLite deserialize support. Give it an existing standalone rollback-format SQLite copy, a checklist obtained separately, and both expected SHA-256 values from an independent approved source.

```sh
python -B qualify_pairs.py restored.sqlite pairs.json \
 --database-sha256 EXPECTED_DATABASE_SHA256 \
 --checklist-sha256 EXPECTED_CHECKLIST_SHA256
python -B -m unittest -v
```

The database has ordinary tables `station(id TEXT PRIMARY KEY)` and `observation(id TEXT PRIMARY KEY, station_id TEXT NOT NULL)`. Unrelated database objects may be present; the relationship checks do not inspect them. The checklist is `{"schema":"sentinel.sqlite.restore-pairs.v1","pairs":[{"observation_id":"record-1","station_id":"station-1"}]}`. Inputs are capped at 32 MiB and 128 KiB, with at most 1,000 required pairs. Exit 0 means the required links and global orphan check passed; 1 returns a hold with counts and affected required IDs; 2 rejects the inputs and emits no result JSON.

The SQLite copy is read into memory in query-only mode. It does not open a live service, acquire a device, or copy a WAL sidecar. Extra valid pairs are outside the supplied checklist. The test suite verifies the relationship for 31 public USGS dates under the fixed schema. It does not certify numerical payload values, timestamp accuracy, other database schemas, or live recovery.

See LICENSE and NOTICE for software rights, public USGS data attribution, and provenance.
