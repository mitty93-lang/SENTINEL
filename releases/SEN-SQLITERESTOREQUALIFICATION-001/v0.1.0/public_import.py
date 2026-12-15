"""Create an actual standalone SQLite backup from a pinned USGS daily-values export."""
import argparse,base64,csv,hashlib,io,json,re,sqlite3,sys
from pathlib import Path
from datetime import datetime
from decimal import Decimal
def sha(x):return hashlib.sha256(x).hexdigest()
def source(path,expected):
    with path.open('rb') as f:raw=f.read(1000001)
    if len(raw)>1000000 or sha(raw)!=expected:raise ValueError('USGS source digest or size failure')
    lines=[x for x in raw.decode('utf-8-sig').splitlines() if x and not x.startswith('#')]
    reader=csv.reader(lines,delimiter='\t');header=next(reader);types=next(reader)
    if header[:3]!=['agency_cd','site_no','datetime'] or len(header)!=5 or len(types)!=5 or not header[3].endswith('_00060_00003'):
        raise ValueError('unsupported daily-values schema')
    result=[]
    for row in reader:
        if len(row)!=5 or row[0]!='USGS' or row[1]!='01646500' or not row[4].startswith('A'):raise ValueError('unexpected station or provisional row')
        day=datetime.strptime(row[2],'%Y-%m-%d').strftime('%Y-%m-%d')
        if day!=row[2] or not day.startswith('2024-12-') or not re.fullmatch(r'[0-9]+(?:\.[0-9]+)?',row[3]):
            raise ValueError('unexpected day or discharge')
        result.append(('reading-'+day,(row[3]+' cfs').encode()))
    if len(result)!=31 or len(set(k for k,_ in result))!=31:raise ValueError('expected all 31 unique daily records')
    return result
def main():
    p=argparse.ArgumentParser()
    p.add_argument('source',type=Path);p.add_argument('--source-sha256',required=True);a=p.parse_args()
    rows=source(a.source,a.source_sha256)
    src=sqlite3.connect(':memory:');dst=sqlite3.connect(':memory:')
    try:
        src.execute('CREATE TABLE restore_records(record_id TEXT PRIMARY KEY,body BLOB NOT NULL)')
        src.executemany('INSERT INTO restore_records VALUES (?,?)',rows);src.commit()
        src.backup(dst);raw=dst.serialize()
    finally:src.close();dst.close()
    expected={k:sha(v) for k,v in rows}
    # Historical readings are not incident times. These three timestamps are a declared lab scenario.
    values=dict(schema=1,owner='recovery-review',snapshot_base64=base64.b64encode(raw).decode(),snapshot_sha256=sha(raw),expected_records=expected,
                chronology=dict(recovery_point='2026-12-15T08:55:00Z',interrupted='2026-12-15T09:00:00Z',verified='2026-12-15T09:12:00Z'),policy=dict(rto_seconds=900,rpo_seconds=300))
    print(json.dumps(values,sort_keys=True,indent=2))
if __name__=='__main__':sys.exit(main())
