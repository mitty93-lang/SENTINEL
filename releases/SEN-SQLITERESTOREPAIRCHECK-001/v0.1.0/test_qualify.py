"""Saved-copy controls and public USGS inventory replay."""
from pathlib import Path
import hashlib
import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent
def sha(raw):
    return hashlib.sha256(raw).hexdigest()


class Qualify(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name)
        self.db = self.path/"restored.sqlite"
        self.pairs = self.path/"pairs.json"

    def store(self, parents, records, expected, changes=None):
        with sqlite3.connect(self.db) as c:
            c.executescript("CREATE TABLE station(id TEXT PRIMARY KEY);"
                            "CREATE TABLE observation(id TEXT PRIMARY KEY, station_id TEXT NOT NULL);")
            c.executemany("INSERT INTO station VALUES (?)", [(p,) for p in parents])
            c.executemany("INSERT INTO observation VALUES (?,?)", records)
            if changes:
                c.executescript(changes)
        self.pairs.write_text(json.dumps({"schema":"sentinel.sqlite.restore-pairs.v1","pairs":[
            {"observation_id":o,"station_id":s} for o,s in expected]}), encoding="utf-8")

    def run_cli(self, dbpin=None, pairpin=None):
        before = self.db.read_bytes()
        actual = subprocess.run([sys.executable,"-B",str(ROOT/"qualify_pairs.py"),str(self.db),str(self.pairs),
            "--database-sha256",dbpin or sha(before),"--checklist-sha256",pairpin or sha(self.pairs.read_bytes())],
            capture_output=True,text=True,timeout=10)
        self.assertEqual(before,self.db.read_bytes())
        return actual.returncode,json.loads(actual.stdout) if actual.stdout else None

    def test_public_usgs_restore(self):
        raw=(ROOT/"usgs-potomac-dec2024.rdb").read_bytes()
        self.assertEqual(sha(raw),"1db60af88a0dfc71eb234b867eb52d099cbb294ade26fac769ddf4771f7badd2")
        records=[(p[2],p[1]) for line in raw.decode().splitlines()
                 if (p:=line.split("\t"))[0]=="USGS"]
        self.assertEqual(len(records),31)
        self.store(sorted({s for _,s in records}),records,records)
        status,result=self.run_cli()
        self.assertEqual(status,0)
        self.assertEqual(result["expected_pairs"],31)
        self.assertEqual(result["orphan_observations"],0)

    def test_swapped_valid_parents_and_extra_valid_record(self):
        self.store(["A","B"],[("x","B"),("y","A"),("z","A")],[("x","A"),("y","B")])
        status,result=self.run_cli()
        self.assertEqual(status,1)
        self.assertEqual(result["incorrect_pairs"],["x","y"])
        self.assertEqual(result["missing_observations"],[])
        self.assertEqual(result["orphan_observations"],0)

    def test_missing_and_orphan_are_separate(self):
        self.store(["A","B"],[("x","A"),("z","absent")],[("x","A"),("y","B")])
        status,result=self.run_cli()
        self.assertEqual(status,1)
        self.assertEqual(result["missing_observations"],["y"])
        self.assertEqual(result["incorrect_pairs"],[])
        self.assertEqual(result["orphan_observations"],1)

    def test_required_subset_accepts_extra_valid_record(self):
        self.store(["A","B"],[("x","A"),("z","B")],[("x","A")])
        self.assertEqual(self.run_cli()[0],0)

    def test_pin_mismatches_reject_both_inputs(self):
        self.store(["A"],[("x","A")],[("x","A")])
        self.assertEqual(self.run_cli(dbpin="0"*64),(2,None))
        self.assertEqual(self.run_cli(pairpin="0"*64),(2,None))

    def test_empty_checklist_rejected(self):
        self.store(["A"],[("x","A")],[])
        self.assertEqual(self.run_cli(),(2,None))

    def test_noncanonical_schema_rejected(self):
        self.store(["A"],[("x","A")],[("x","A")],
            "ALTER TABLE observation ADD COLUMN extra TEXT GENERATED ALWAYS AS (id);")
        self.assertEqual(self.run_cli(),(2,None))

    def test_standalone_only_rejects_wal_header(self):
        self.store(["A"],[("x","A")],[("x","A")])
        with sqlite3.connect(self.db) as c:
            self.assertEqual(c.execute("PRAGMA journal_mode=WAL").fetchone(),("wal",))
        self.assertEqual(self.run_cli(),(2,None))

    def test_nullable_station_column_rejected_even_when_values_present(self):
        self.store(["A"],[("x","A")],[("x","A")],"""
            ALTER TABLE observation RENAME TO original;
            CREATE TABLE observation(id TEXT PRIMARY KEY, station_id TEXT);
            INSERT INTO observation SELECT * FROM original;
            DROP TABLE original;
        """)
        self.assertEqual(self.run_cli(),(2,None))

    def test_unrelated_table_not_used_for_relationship_check(self):
        self.store(["A"],[("x","A")],[("x","A")],"""
            CREATE TABLE unrelated (id TEXT, station_id TEXT);
            INSERT INTO unrelated VALUES ('x','unknown');
        """)
        status, result = self.run_cli()
        self.assertEqual(status,0)
        self.assertEqual(result["orphan_observations"],0)
