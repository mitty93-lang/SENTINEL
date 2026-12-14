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
    fields(data,"schema editions commitments")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    editions={}
    for e in collection(data["editions"]):
        fields(e,"edition support_from support_through components")
        k=word(e["edition"])
        a,b=day(e["support_from"]),day(e["support_through"])
        comps=[word(x) for x in collection(e["components"])]
        if k in editions or b<a or len(set(comps))!=len(comps): raise ValueError("Invalid edition support promise")
        editions[k]=(a,b,set(comps))
    if sum(len(x[2]) for x in editions.values())>200000: raise ValueError("Support matrix too large")
    windows=defaultdict(list)
    seen=set()
    for r in collection(data["commitments"]):
        fields(r,"receipt edition component coverage_from coverage_through")
        rid,k,c=(word(r[x]) for x in ("receipt","edition","component"))
        first,last=day(r["coverage_from"]),day(r["coverage_through"])
        if rid in seen or k not in editions or c not in editions[k][2] or last<first: raise ValueError("Invalid commitment receipt")
        seen.add(rid)
        windows[k,c].append((first.toordinal(),last.toordinal()))
    out={}
    for k,(start,end,comps) in sorted(editions.items()):
        begin,finish=start.toordinal(),end.toordinal()
        checks={}
        for c in sorted(comps):
            intervals=sorted((max(a,begin),min(b,finish)) for a,b in windows[k,c] if b>=begin and a<=finish)
            gaps=[]
            cursor=begin
            for a,b in intervals:
                if a>cursor: gaps.append((cursor,a-1))
                cursor=max(cursor,b+1)
            if cursor<=finish: gaps.append((cursor,finish))
            if gaps:
                checks[c]={"uncovered_days":sum(b-a+1 for a,b in gaps),"gaps":[[date.fromordinal(a).isoformat(),date.fromordinal(b).isoformat()] for a,b in gaps]}
        out[k]={"state":"review" if checks else "ready","component_gaps":checks,"required_component_count":len(comps)}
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
