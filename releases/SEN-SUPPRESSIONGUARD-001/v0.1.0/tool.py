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
    fields(data,"schema tables")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    def count(x):
        if type(x) is not int or not 0<=x<=10**9: raise ValueError("Invalid count")
        return x
    out={}
    for t in collection(data["tables"]):
        fields(t,"id published_total cells")
        key=word(t["id"]); total=count(t["published_total"])
        if key in out: raise ValueError("Duplicate table")
        published=0; bounds=[]; ids=set()
        for c in collection(t["cells"]):
            if not isinstance(c,dict): raise ValueError("Invalid cell")
            fields(c,"id published" if "published" in c else "id lower upper")
            ident=word(c["id"])
            if ident in ids: raise ValueError("Duplicate cell")
            ids.add(ident)
            if "published" in c: published+=count(c["published"])
            else:
                lo,hi=count(c["lower"]),count(c["upper"])
                if lo>hi: raise ValueError("Inverted bounds")
                bounds.append((lo,hi))
        remaining=total-published
        lower=sum(lo for lo,_ in bounds); upper=sum(hi for _,hi in bounds)
        consistent=lower<=remaining<=upper
        issues=[]; singletons=None
        if not consistent: issues.append("inconsistent_table")
        else:
            singletons=0
            for lo,hi in bounds:
                effective_low=max(lo,remaining-(upper-hi))
                effective_high=min(hi,remaining-(lower-lo))
                if effective_low==effective_high: singletons+=1
            if singletons: issues.append("suppression_not_effective")
        out[key]={"state":"review" if issues else "ready","issues":issues,
                  "suppressed_cells":len(bounds),"reconstructable_cells":singletons}
    return out

def main():
    parser=argparse.ArgumentParser(description="SuppressionGuard: offline evidence review.")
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
