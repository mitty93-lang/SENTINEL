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
    fields(data,"schema periods shifts")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    def minute(x):
        v=word(x,r"[0-9]{2}:[0-9]{2}")
        h,m=map(int,v.split(":"))
        if not (0<=h<24 and 0<=m<60 or h==24 and m==0): raise ValueError("Invalid UTC clock")
        return h*60+m
    def stamp(v): return "%02d:%02d"%(v//60,v%60)
    periods={}
    for p in collection(data["periods"]):
        fields(p,"desk day from_utc until_utc minimum_reviewers")
        desk=word(p["desk"])
        d=day(p["day"]).isoformat()
        lo,hi=minute(p["from_utc"]),minute(p["until_utc"])
        n=p["minimum_reviewers"]
        if (desk,d) in periods or lo>=hi or type(n) is not int or not 1<=n<=100: raise ValueError("Invalid coverage window")
        periods[desk,d]=(lo,hi,n)
    events=defaultdict(list)
    seen=set()
    for s in collection(data["shifts"]):
        fields(s,"receipt desk day reviewer from_utc until_utc")
        rid,desk,r=(word(s[k]) for k in ("receipt","desk","reviewer"))
        d=day(s["day"]).isoformat()
        a,b=minute(s["from_utc"]),minute(s["until_utc"])
        key=desk,d
        if rid in seen or key not in periods or a>=b: raise ValueError("Invalid shift commitment")
        seen.add(rid)
        lo,hi,_=periods[key]
        a,b=max(a,lo),min(b,hi)
        if a<b: events[key].extend([(a,r,1),(b,r,-1)])
    grouped=defaultdict(dict)
    for key,(lo,hi,n) in sorted(periods.items()):
        marks=defaultdict(Counter)
        for at,reviewer,delta in events[key]: marks[at][reviewer]+=delta
        points=sorted({lo,hi,*marks})
        current=Counter(); active=0; gaps=[]; minimum=None
        for a,b in zip(points,points[1:]):
            for r,d in marks[a].items():
                previous=current[r]
                current[r]+=d
                active+=int(current[r]>0)-int(previous>0)
            minimum=active if minimum is None else min(minimum,active)
            if active<n:
                if gaps and gaps[-1][1]==a: gaps[-1]=(gaps[-1][0],b)
                else: gaps.append((a,b))
        grouped[key[0]][key[1]]={"understaffed_minutes":sum(b-a for a,b in gaps),"uncovered_intervals_utc":[[stamp(a),stamp(b)] for a,b in gaps],"minimum_observed_reviewers":minimum,"minimum_required_reviewers":n}
    return {k:{"state":"review" if any(x["understaffed_minutes"] for x in v.values()) else "ready","days":v} for k,v in grouped.items()}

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
