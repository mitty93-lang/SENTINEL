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
    from decimal import Decimal
    fields(data,"schema tables")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    def ceiling(a,b): return -((-a)//b)
    out={}
    for t in collection(data["tables"]):
        fields(t,"id denominator decimal_places shares")
        key=word(t["id"]); total=t["denominator"]; places=t["decimal_places"]
        if key in out or type(total) is not int or not 1<=total<=10**9 or type(places) is not int or not 0<=places<=4:
            raise ValueError("Invalid table policy")
        scale=10**places; unit=200*scale; seen=set(); subtotal_min=0; subtotal_max=0; issues=[]; bounds={}
        pattern=r"(?:0|[1-9][0-9]{0,2})"+(r"\.[0-9]{"+str(places)+"}" if places else "")
        for s in collection(t["shares"]):
            fields(s,"id percent")
            label=word(s["id"]); value=word(s["percent"],pattern)
            if label in seen: raise ValueError("Duplicate category")
            seen.add(label); k=int(Decimal(value)*scale)
            if not 0<=k<=100*scale: raise ValueError("Out of range percentage")
            lo=max(0,ceiling((2*k-1)*total,unit))
            hi=min(total,ceiling((2*k+1)*total,unit)-1)
            bounds[label]=[lo,hi] if lo<=hi else None
            if lo>hi: issues.append("no_integer_count_for_"+label)
            subtotal_min+=lo; subtotal_max+=hi
        if not issues and not subtotal_min<=total<=subtotal_max: issues.append("shares_cannot_partition_total")
        out[key]={"state":"review" if issues else "ready","issues":issues,"integer_count_bounds":bounds}
    return out

def main():
    parser=argparse.ArgumentParser(description="RoundedShareAudit: offline evidence review.")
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
