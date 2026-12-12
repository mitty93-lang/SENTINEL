# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
# SENTINEL | Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC
"""Replay synthetic security telemetry to a local stdout pipeline."""
import argparse,json,math,sys,time
from pathlib import Path

CREDIT="SENTINEL | Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/NULLIFY | https://github.com/mitty93-lang/SENTINEL"


def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d: raise ValueError("duplicate JSON key: "+k)
        d[k]=v
    return d


def invalid(s): raise ValueError("invalid JSON number: "+s)


def replay(doc, output, pace=None, now=time.monotonic, sleep=time.sleep):
    if not isinstance(doc,dict) or doc.get("schema")!="sentinel.synthetic-fixture.v1":
        raise ValueError("expected sentinel.synthetic-fixture.v1")
    rows=doc.get("events")
    if not isinstance(rows,list) or not 1<=len(rows)<=10000:
        raise ValueError("expected 1 to 10000 events")
    ids=set()
    ordered=[]
    for i,row in enumerate(rows):
        if not isinstance(row,dict) or set(row)!={"offset_ms","id","event"}:
            raise ValueError(f"invalid event entry {i+1}")
        k,ms,event=row["id"],row["offset_ms"],row["event"]
        if not isinstance(k,str) or not 1<=len(k)<=128 or not k.strip() or k in ids:
            raise ValueError(f"invalid or duplicate event ID at entry {i+1}")
        if type(ms) is not int or not 0<=ms<=3600000 or not isinstance(event,dict):
            raise ValueError(f"invalid event offset or payload at entry {i+1}")
        ids.add(k)
        line=json.dumps({"synthetic":True,"fixture_id":k,"offset_ms":ms,"event":event},allow_nan=False,sort_keys=True)
        ordered.append((ms,i,line))
    if pace is not None:
        if not math.isfinite(pace) or pace<=0 or max(o[0] for o in ordered)/1000/pace>60:
            raise ValueError("paced replay must finish within 60 seconds")
    start=now()
    for ms,_,line in sorted(ordered):
        if pace is not None:
            remaining=start+ms/1000/pace-now()
            if remaining>0: sleep(remaining)
        output.write(line+"\n")
        output.flush()
    return len(ordered)


def main():
    print(CREDIT,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("fixture",type=Path)
    p.add_argument("--speed",type=float,help="pace relative to fixture time; default emits immediately")
    a=p.parse_args()
    try:
        if not a.fixture.is_file() or a.fixture.stat().st_size>8*1024*1024:
            raise ValueError("expected a regular fixture up to 8 MiB")
        d=json.loads(a.fixture.read_text(encoding="utf-8-sig"),object_pairs_hook=unique,parse_constant=invalid)
        n=replay(d,sys.stdout,a.speed)
    except (OSError,ValueError,RecursionError) as e:
        print(f"replay failed: {e}",file=sys.stderr)
        return 2
    print(f"Replayed {n} event(s).",file=sys.stderr)
    return 0


if __name__=="__main__":
    sys.exit(main())
