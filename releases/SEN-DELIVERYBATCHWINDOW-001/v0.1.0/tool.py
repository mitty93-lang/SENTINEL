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
    from datetime import datetime,timedelta
    fields(data,"schema feeds")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    def stamp(x):
        return datetime.strptime(word(x,r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}Z"),"%Y-%m-%dT%H:%MZ")
    out={}
    for f in collection(data["feeds"]):
        fields(f,"id period_minutes expected_from expected_until received")
        k=word(f["id"]); period=f["period_minutes"]
        if k in out or type(period) is not int or not 1<=period<=1440: raise ValueError("Invalid feed or cadence")
        start,stop=stamp(f["expected_from"]),stamp(f["expected_until"])
        span=stop-start; step=timedelta(minutes=period)
        if not 1<=span//step<=20000 or span%step: raise ValueError("Invalid observation window")
        seen=set(); stray=0; duplicates=0; raw=f["received"]
        if not isinstance(raw,list) or len(raw)>20000: raise ValueError("Invalid receipts")
        for x in raw:
            at=stamp(x)
            if not start<=at<stop or (at-start)%step:
                stray+=1; continue
            offset=(at-start)//step
            if offset in seen: duplicates+=1
            seen.add(offset)
        slots=span//step
        first=next((i for i in range(slots) if i not in seen),None)
        sample=(start+first*step).strftime("%Y-%m-%dT%H:%MZ") if first is not None else None
        out[k]={"state":"review" if first is not None or stray or duplicates else "ready",
                "expected_batches":slots,"matched_batches":len(seen),"missing_batches":slots-len(seen),
                "first_missing":sample,"off_grid_or_outside":stray,"duplicate_receipts":duplicates}
    return out

def main():
    parser=argparse.ArgumentParser(description="Review saved batch receipt sequence.")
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
