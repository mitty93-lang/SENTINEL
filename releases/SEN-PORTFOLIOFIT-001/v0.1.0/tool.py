# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Analyze declared control coverage from saved records."""
import argparse
from collections import Counter, defaultdict
from datetime import date
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat
import sys

CREDIT = "Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/NULLIFY"
LIMIT = 8 * 1024 * 1024


def pairs(obj):
    data = {}
    for k,v in obj:
        if k in data:
            raise ValueError("Duplicate JSON field")
        data[k] = v
    return data

def read(path):
    fd = os.open(path, os.O_RDONLY | getattr(os,"O_NONBLOCK",0) | getattr(os,"O_BINARY",0))
    with os.fdopen(fd,"rb") as file:
        if not stat.S_ISREG(os.fstat(file.fileno()).st_mode):
            raise ValueError("Input must be a regular file")
        raw = file.read(LIMIT+1)
    if len(raw)>LIMIT:
        raise ValueError("Input exceeds 8 MiB")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=pairs), sha256(raw).hexdigest()

def fields(value, keys):
    if not isinstance(value,dict) or set(value)!=set(keys.split()):
        raise ValueError("Unexpected record fields")

def word(value, pattern=r"[a-z0-9][a-z0-9_-]{0,63}"):
    if not isinstance(value,str) or not re.fullmatch(pattern,value):
        raise ValueError("Invalid identifier")
    return value

def day(value):
    value=word(value,r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
    return date.fromisoformat(value)

def collection(rows):
    if not isinstance(rows,list) or not 1<=len(rows)<=20000: raise ValueError()
    return rows

def audit(data):
    fields(data,"schema periods teams work")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError()
    def caps(items):
        out={}
        for x in collection(items):
            fields(x,"id limit"); k=word(x["id"]); n=x["limit"]
            if k in out or type(n) is not int or not 1<=n<=1000000: raise ValueError()
            out[k]=n
        return out
    periods=caps(data["periods"]); order={k:i for i,k in enumerate(periods)}
    teams=caps(data["teams"]); work={}; budget=Counter(); capacity=Counter()
    for x in collection(data["work"]):
        fields(x,"id period team hours needs"); k=word(x["id"]); p=word(x["period"]); t=word(x["team"]); n=x["hours"]
        needs=x["needs"]
        if not isinstance(needs,list) or len(needs)>64: raise ValueError()
        deps={word(v) for v in needs}
        if k in work or p not in periods or t not in teams or type(n) is not int or not 1<=n<=1000000 or len(needs)!=len(deps): raise ValueError()
        work[k]=(p,t,n,deps); budget[p]+=n; capacity[p,t]+=n
    cnt={k:len(v[3]) for k,v in work.items()}; edges=defaultdict(list); queue=sorted(k for k in cnt if not cnt[k])
    for k,(_,_,_,deps) in work.items():
        for dep in sorted(deps):
            if dep not in work: raise ValueError()
            edges[dep].append(k)
    for k in queue:
        for v in edges[k]:
            cnt[v]-=1
            if not cnt[v]: queue.append(v)
    if len(queue)!=len(work): raise ValueError()
    out={}
    for k,(p,t,n,deps) in sorted(work.items()):
        late=sorted(v for v in deps if order[work[v][0]]>order[p])
        issues=[]
        if late: issues.append("prerequisite-in-later-period")
        if budget[p]>periods[p]: issues.append("period-over-budget")
        if capacity[p,t]>teams[t]: issues.append("team-over-capacity")
        out[k]=dict(state="review" if issues else "ready",issues=issues,later_prerequisites=late,
                    period=p,period_hours=budget[p],period_limit=periods[p],team=t,team_hours=capacity[p,t],team_limit=teams[t])
    return out

def main():
    parser=argparse.ArgumentParser(description="Compare administrative application access declarations with approved operation rules.")
    parser.add_argument("packet",type=Path); args=parser.parse_args()
    print(CREDIT,file=sys.stderr)
    try:
        data,digest=read(args.packet); rows=audit(data)
    except (OSError,ValueError,RecursionError):
        print("Invalid packet",file=sys.stderr); return 2
    n=sum(x["state"]!="ready" for x in rows.values())
    print(json.dumps(dict(rows=rows,input_sha256=digest,needs_review=n),sort_keys=True))
    return int(bool(n))
if __name__=="__main__": sys.exit(main())
