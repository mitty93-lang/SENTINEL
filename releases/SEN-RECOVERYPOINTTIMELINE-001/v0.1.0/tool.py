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
    fields(data,"begin end max_gap_seconds receipts")
    def utc(x):
        return datetime.fromisoformat(word(x,r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z").replace("Z","+00:00"))
    start,end=utc(data["begin"]),utc(data["end"])
    cap=data["max_gap_seconds"]
    if not start<end or type(cap) is not int or not 0<=cap<=10**9: raise ValueError("Invalid window")
    points=set(); ids=set()
    for r in collection(data["receipts"]):
        fields(r,"id point verified_at")
        k=word(r["id"]); a,b=utc(r["point"]),utc(r["verified_at"])
        if k in ids or not start<=a<=b<=end: raise ValueError("Invalid or duplicate receipt")
        ids.add(k); points.add(a)
    ordered=sorted(points)
    longest=max((int((b-a).total_seconds()) for a,b in zip([start]+ordered,ordered)),default=0)
    trailing=int((end-ordered[-1]).total_seconds())
    issues=[]
    if longest>cap: issues.append("historical_gap_exceeded")
    if trailing>cap: issues.append("trailing_freshness_exceeded")
    return {"timeline":{"state":"review" if issues else "ready","issues":issues,"historical_gap_seconds":longest,"trailing_gap_seconds":trailing,"distinct_recovery_points":len(points)}}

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
