import base64,hashlib,json,sqlite3
from pathlib import Path
def native(rows):
    c=sqlite3.connect(':memory:');c.execute('create table restore_records(record_id text primary key,body blob not null)')
    c.executemany('insert into restore_records values (?,?)',rows);c.commit()
    try:return c.serialize()
    finally:c.close()
def materialize(path,b):
    p=dict(schema=1,owner='recovery-team',snapshot_base64=base64.b64encode(b).decode() if b is not None else None,
           snapshot_sha256=hashlib.sha256(b or b'').hexdigest(),expected_records={k:hashlib.sha256(v).hexdigest() for k,v in [('sample-a',b'alpha'),('sample-b',b'beta')]},
           chronology=dict(recovery_point='2026-12-15T08:55:00Z',interrupted='2026-12-15T09:00:00Z',verified='2026-12-15T09:12:00Z'),
           policy=dict(rto_seconds=900,rpo_seconds=300))
    Path(path).write_text(json.dumps(p,sort_keys=True,indent=2)+'\n')
full=native([('sample-a',b'alpha'),('sample-b',b'beta')])
materialize('complete.json',full)
materialize('incomplete.json',native([('sample-a',b'alpha')]))
materialize('corrupt.json',full[:512])
materialize('missing.json',None)
