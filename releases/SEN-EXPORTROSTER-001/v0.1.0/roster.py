# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Offline software inventory normalization and coverage reconciliation."""
import argparse,csv,hashlib,io,json,re,sys
from pathlib import Path
FIELD=('asset_id','owner','version','sha256')
ID=re.compile(r'[A-Za-z0-9][A-Za-z0-9_.+-]{0,95}\Z')
HASH=re.compile(r'[0-9a-f]{64}\Z')
def read(path,sha):
    if not HASH.fullmatch(sha) or path.is_symlink() or not path.is_file(): raise ValueError('input must be a pinned regular file')
    with path.open('rb') as f: b=f.read(2_000_001)
    if len(b)>2_000_000 or hashlib.sha256(b).hexdigest()!=sha: raise ValueError('input length or SHA-256 rejected')
    return b
def add(rows,k,v):
    if any(not ID.fullmatch(v[i]) for i in FIELD[:3]) or not HASH.fullmatch(v['sha256']): raise ValueError('invalid normalized fields')
    if k in rows or len(rows)>=10000:raise ValueError('duplicate ID or row cap')
    rows[k]=v
def unique(seq):
    d={}
    for k,v in seq:
        if k in d:raise ValueError('duplicate JSON key')
        d[k]=v
    return d
def expected(raw, require_nonempty=True):
    src=csv.DictReader(io.StringIO(raw.decode('utf-8-sig'),newline=''),strict=True)
    if tuple(src.fieldnames or ())!=FIELD:raise ValueError('bad expected CSV header')
    out={}
    for v in src:
        if set(v)!=set(FIELD) or any(x is None for x in v.values()):raise ValueError('invalid CSV row')
        add(out,v['asset_id'],v)
    if require_nonempty and not out:raise ValueError('empty authoritative roster')
    return out
def observed(raw,source):
    if source=="csv":return expected(raw, False)
    d=json.loads(raw,object_pairs_hook=unique)
    if type(d) is not dict or set(d)!={'entries'} or type(d['entries']) is not list:raise ValueError('invalid observed export schema')
    out={}
    for item in d['entries']:
        if type(item) is not dict or set(item)!={'id','team','release','archive_sha256'} or any(type(v) is not str for v in item.values()):raise ValueError('invalid observation')
        v=dict(zip(FIELD,(item['id'],item['team'],item['release'],item['archive_sha256'])))
        add(out,v['asset_id'],v)
    return out
def compare(e,o):
    rows=[]
    for k in sorted(e.keys()|o.keys()):
        a,b=e.get(k),o.get(k)
        changes=['not_in_authoritative_roster'] if a is None else ['missing_observation'] if b is None else [key+'_differs' for key in FIELD[1:] if a[key]!=b[key]]
        rows.append({'asset_id':k,'owner':a['owner'] if a else None,'state':'hold' if changes else 'match','findings':changes})
    return rows
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for s in ('expected','baseline','candidate'):
        p.add_argument('--'+s,type=Path,required=True);p.add_argument('--'+s+'-sha',required=True)
    p.add_argument('--format',choices=('csv','json'),default='json');p.add_argument('--receipt',type=Path,required=True);a=p.parse_args()
    try:
        e=expected(read(a.expected,a.expected_sha))
        b=compare(e,observed(read(a.baseline,a.baseline_sha),a.format))
        c=compare(e,observed(read(a.candidate,a.candidate_sha),a.format))
        # Each distinct observed issue must clear, not merely disappear with its record.
        outstanding=[r for r in c if r['findings']]
        final={r['asset_id']:r for r in c}
        cleared=[r['asset_id'] for r in b if r['findings'] and r['asset_id'] in final and not final[r['asset_id']]['findings']]
        absent_after_review=[r['asset_id'] for r in b if r['findings'] and r['asset_id'] not in final]
        result=dict(decision='hold' if outstanding or absent_after_review else 'ready_for_owner_review',expected_count=len(e),baseline=b,candidate=c,verified_closures=cleared,removed_unbooked_requires_disposition=absent_after_review,input_sha256={k:getattr(a,k+'_sha') for k in ('expected','baseline','candidate')})
        with a.receipt.open('x',encoding='utf-8') as f:json.dump(result,f,sort_keys=True);f.write('\n')
        return int(result['decision']=='hold')
    except (OSError,ValueError,TypeError,RecursionError,csv.Error) as e:print(e,file=sys.stderr);return 2
if __name__=='__main__':sys.exit(main())
