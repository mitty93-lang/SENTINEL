"""Read-only of an independently pinned saved SQLite restore copy."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import sys

LIMIT_DB = 32 * 1024 * 1024
LIMIT_PAIRS = 128 * 1024
PIN = re.compile(r"[a-f0-9]{64}")
TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,63}")
SCHEMA = "sentinel.sqlite.restore-pairs.v1"


def checked_bytes(path, assumed, cap):
    if not PIN.fullmatch(assumed):
        raise ValueError("Supply a 64-character lowercase SHA-256 digest.")
    with Path(path).open("rb") as handle:
        raw = handle.read(cap + 1)
    if not raw or len(raw) > cap or hashlib.sha256(raw).hexdigest() != assumed:
        raise ValueError("A saved input is empty, too large, or does not match its independent digest.")
    return raw


def unique(pairs):
    obj = {}
    for key, val in pairs:
        if key in obj:
            raise ValueError("Repeated JSON field.")
        obj[key] = val
    return obj


def pair_list(raw):
    data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique)
    if type(data) is not dict or set(data) != {"schema", "pairs"} or data["schema"] != SCHEMA:
        raise ValueError("Unsupported pairs checklist.")
    rows = data["pairs"]
    if type(rows) is not list or not 1 <= len(rows) <= 1000:
        raise ValueError("Supply 1 to 1000 independently required pairs.")
    out = {}
    for row in rows:
        if type(row) is not dict or set(row) != {"observation_id", "station_id"}:
            raise ValueError("Invalid pair shape.")
        obs, station = row["observation_id"], row["station_id"]
        if (not all(type(x) is str and TOKEN.fullmatch(x) for x in (obs, station)) or obs in out):
            raise ValueError("Invalid or repeated required identifier.")
        out[obs] = station
    return out


def qualify(db, expected):
    # SQLite header 18/19 must indicate an independently materialized rollback-mode file,
    # not a WAL-mode source that may omit committed changes from its sidecar.
    if not db.startswith(b"SQLite format 3\0") or db[18:20] != b"\x01\x01":
        raise ValueError("Input must be a standalone SQLite copy in rollback-journal format.")
    c = sqlite3.connect(":memory:")
    try:
        if not hasattr(c, "deserialize"):
            raise ValueError("SQLite deserialize support is required.")
        c.deserialize(db)
        c.execute("PRAGMA query_only=ON")
        c.execute("PRAGMA trusted_schema=OFF")
        required = {"station", "observation"}
        native = {r[1]: r[2] for r in c.execute("PRAGMA main.table_list") if r[1] in required}
        if native != {name: "table" for name in required}:
            raise ValueError("Expected two ordinary SQLite tables.")
        columns = {
            name: [(r[1], r[2].upper(), r[3], r[5], r[6]) for r in c.execute(f"PRAGMA main.table_xinfo({name})")]
            for name in required
        }
        if columns != {"station": [("id", "TEXT", 0, 1, 0)], "observation": [
                ("id", "TEXT", 0, 1, 0), ("station_id", "TEXT", 1, 0, 0)]}:
            raise ValueError("Unsupported SQLite schema.")
        if c.execute("PRAGMA quick_check(1)").fetchone() != ("ok",):
            raise ValueError("SQLite quick check failed.")
        out = {"expected_pairs": len(expected), "incorrect_pairs": [], "missing_observations": [],
               "missing_stations": [], "orphan_observations": 0}
        out["orphan_observations"] = c.execute(
            "SELECT count(*) FROM observation o LEFT JOIN station s ON o.station_id=s.id "
            "WHERE o.id IS NULL OR s.id IS NULL"
        ).fetchone()[0]
        for obs, station in sorted(expected.items()):
            if not c.execute("SELECT 1 FROM station WHERE id=?",(station,)).fetchone():
                out["missing_stations"].append(station)
            result = c.execute("SELECT station_id FROM observation WHERE id=?", (obs,)).fetchone()
            if result is None:
                out["missing_observations"].append(obs)
            elif result[0] != station:
                out["incorrect_pairs"].append(obs)
        out["missing_stations"] = sorted(set(out["missing_stations"]))
        out["status"] = "hold" if any(out[k] for k in (
            "incorrect_pairs", "missing_observations", "missing_stations", "orphan_observations")) else "pass"
        return out
    finally:
        c.close()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("database", type=Path)
    p.add_argument("checklist", type=Path)
    p.add_argument("--database-sha256", required=True)
    p.add_argument("--checklist-sha256", required=True)
    args = p.parse_args()
    try:
        checklist = pair_list(checked_bytes(args.checklist, args.checklist_sha256, LIMIT_PAIRS))
        database = checked_bytes(args.database, args.database_sha256, LIMIT_DB)
        result = qualify(database, checklist)
    except (OSError, ValueError, RecursionError, sqlite3.Error) as exc:
        print(f"Invalid input: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True))
    return int(result["status"] != "pass")


if __name__ == "__main__":
    raise SystemExit(main())
