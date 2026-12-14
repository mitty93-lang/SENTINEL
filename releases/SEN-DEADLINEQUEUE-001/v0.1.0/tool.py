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
    from bisect import bisect_left
    from heapq import heappush, heappop
    fields(data,"schema queues")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    out={}
    for r in collection(data["queues"]):
        fields(r,"queue days items")
        k=word(r["queue"])
        if k in out: raise ValueError("Duplicate queue")
        days={}
        for p in collection(r["days"]):
            fields(p,"day review_slots")
            d=day(p["day"]); n=p["review_slots"]
            if d in days or type(n) is not int or not 0<=n<=20000: raise ValueError("Invalid daily capacity")
            days[d]=n
        pending=[]; seen=set()
        for p in collection(r["items"]):
            fields(p,"case available_from deadline")
            q=word(p["case"]); start,due=day(p["available_from"]),day(p["deadline"])
            if q in seen or start>due: raise ValueError("Invalid case interval")
            seen.add(q); pending.append((start,due,q))
        pending.sort()
        pool=[]; chosen={}; current=0
        for d,n in sorted(days.items()):
            while current<len(pending) and pending[current][0]<=d:
                _,due,label=pending[current]
                heappush(pool,(due,label)); current+=1
            for _ in range(min(n,len(pool))):
                due,label=heappop(pool)
                chosen[label]={"assigned":d.isoformat(),"days_late":max(0,(d-due).days)}
        unscheduled=sorted(seen-set(chosen))
        late=sum(x["days_late"]>0 for x in chosen.values())
        out[k]={"state":"review" if unscheduled or late else "ready","late_count":late,"unscheduled":unscheduled,"assignments":chosen}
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
