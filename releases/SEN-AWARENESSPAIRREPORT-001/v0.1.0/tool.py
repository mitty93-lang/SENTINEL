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
    from fractions import Fraction
    fields(data,"schema sessions")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    def number(v,a,b):
        if type(v) is not int or not a<=v<=b: raise ValueError("Invalid score or policy")
        return v
    def scoremap(rows,cap):
        out={}
        for r in collection(rows):
            fields(r,"pair score")
            k=word(r["pair"])
            if k in out: raise ValueError("Duplicate pair")
            out[k]=number(r["score"],0,cap)
        return out
    out={}
    for r in collection(data["sessions"]):
        fields(r,"session score_max min_matched max_unpaired_basis_points before after")
        k=word(r["session"])
        if k in out: raise ValueError("Duplicate session")
        cap=number(r["score_max"],1,10000); minimum=number(r["min_matched"],1,20000)
        allowance=number(r["max_unpaired_basis_points"],0,10000)
        before,after=scoremap(r["before"],cap),scoremap(r["after"],cap)
        common=before.keys()&after.keys()
        total=len(before.keys()|after.keys())
        issues=[]
        if len(common)<minimum: issues.append("insufficient_pairs")
        if (total-len(common))*10000>allowance*total: issues.append("unpaired_above_limit")
        changes=[after[x]-before[x] for x in common]
        out[k]={"state":"review" if issues else "ready","issues":issues,
                "matched":len(common),"before_only":len(before)-len(common),
                "after_only":len(after)-len(common),"improved":sum(x>0 for x in changes),
                "same":changes.count(0),"declined":sum(x<0 for x in changes),
                "exact_mean_change":str(Fraction(sum(changes),len(changes))) if common else None}
    return out

def main():
    parser=argparse.ArgumentParser(description="Summarize before and after awareness exercise scores using matched local tokens.")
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
