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
    from datetime import datetime
    fields(data,"schema windows receipts")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    def instant(v):
        return datetime.fromisoformat(word(v,r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z").replace("Z","+00:00"))
    windows={}
    for w in collection(data["windows"]):
        fields(w,"stream begin end minimum_sources")
        k=word(w["stream"]); a,b=instant(w["begin"]),instant(w["end"]); need=w["minimum_sources"]
        if k in windows or not a<b or type(need) is not int or not 1<=need<=30: raise ValueError("Invalid window")
        windows[k]=(a,b,need)
    events=defaultdict(lambda:defaultdict(Counter)); seen=set()
    for r in collection(data["receipts"]):
        fields(r,"receipt stream source begin end")
        i,k,s=(word(r[x]) for x in ("receipt","stream","source"))
        a,b=instant(r["begin"]),instant(r["end"])
        if i in seen or k not in windows or not a<b: raise ValueError("Invalid receipt")
        seen.add(i); lo,hi,_=windows[k]; a,b=max(a,lo),min(b,hi)
        if a<b: events[k][a][s]+=1; events[k][b][s]-=1
    result={}
    for k,(lo,hi,need) in windows.items():
        marks=events[k]; points=sorted({lo,hi,*marks}); counts=Counter(); active=0; gaps=[]
        for a,b in zip(points,points[1:]):
            for s,v in marks[a].items():
                was=counts[s]>0; counts[s]+=v; active+=int(counts[s]>0)-int(was)
            if active<need:
                if gaps and gaps[-1][1]==a and gaps[-1][2]==active: gaps[-1]=(gaps[-1][0],b,active)
                else: gaps.append((a,b,active))
        result[k]={"state":"review" if gaps else "ready","uncovered_seconds":sum(int((b-a).total_seconds()) for a,b,_ in gaps),"gaps":[{"begin":a.isoformat(),"end":b.isoformat(),"reported_sources":n} for a,b,n in gaps]}
    return result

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
