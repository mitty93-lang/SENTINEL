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
    fields(data,"schema as_of cohorts windows")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    as_of=day(data["as_of"]).toordinal()
    windows=defaultdict(list); seen=set()
    for w in collection(data["windows"]):
        fields(w,"profile from through assessor")
        profile=word(w["profile"]); assessor=word(w["assessor"])
        start,end=day(w["from"]).toordinal(),day(w["through"]).toordinal()
        row=(profile,start,end,assessor)
        if start>end or row in seen: raise ValueError("Invalid or duplicate support window")
        seen.add(row); windows[profile].append((start,end,assessor))
    prepared={}
    scan_budget=1000000
    out={}
    for r in collection(data["cohorts"]):
        fields(r,"id owner profile retain_through")
        ident=word(r["id"]); owner=word(r["owner"]); profile=word(r["profile"])
        end=day(r["retain_through"]).toordinal()
        if ident in out: raise ValueError("Duplicate cohort")
        if end<as_of:
            out[ident]={"state":"ready","expired_as_of":True,"gap_days":0,"first_gap":None}; continue
        key=(profile,owner)
        if key not in prepared:
            if (len(prepared)+1)*len(seen)>1000000: raise ValueError("Too many distinct profile and owner combinations")
            prepared[key]=sorted((lo,hi) for lo,hi,a in windows[profile] if a!=owner)
        scan_budget-=len(prepared[key])
        if scan_budget<0: raise ValueError("Window comparisons exceed budget")
        pos=as_of; gaps=0; first=None
        for lo,hi in prepared[key]:
            if hi<pos: continue
            if lo>end: break
            if lo>pos:
                if first is None: first=pos
                gaps+=lo-pos
            pos=max(pos,hi+1)
            if pos>end: break
        if pos<=end:
            if first is None: first=pos
            gaps+=end-pos+1
        out[ident]={"state":"review" if gaps else "ready","expired_as_of":False,"gap_days":gaps,
                    "first_gap":date.fromordinal(first).isoformat() if first is not None else None}
    return out

def main():
    parser=argparse.ArgumentParser(description="Review encryption migration archive readability coverage from declared windows.")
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
