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
    fields(data,"schema plans")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    def count(x):
        if type(x) is not int or not 0<=x<=1000000000: raise ValueError("Invalid count")
        return x
    out={}
    for r in collection(data["plans"]):
        fields(r,"plan review_budget strata")
        k=word(r["plan"]); budget=count(r["review_budget"])
        if k in out: raise ValueError("Duplicate plan")
        caps={}; alloc={}
        for s in collection(r["strata"]):
            fields(s,"stratum population minimum")
            n=word(s["stratum"]); cap,floor=count(s["population"]),count(s["minimum"])
            if n in caps or floor>cap: raise ValueError("Invalid stratum")
            caps[n]=cap
            alloc[n]=floor
        minimum=sum(alloc.values()); total=sum(caps.values())
        reasons=[]
        if budget<minimum: reasons.append("budget_below_minimum")
        if budget>total: reasons.append("budget_above_population")
        if reasons:
            out[k]={"state":"review","issues":reasons,"minimum":minimum,"population":total,"allocation":None}
            continue
        seats=budget-minimum; available=total-minimum
        remainder={}
        if available:
            for n in sorted(caps):
                top=seats*(caps[n]-alloc[n])
                whole,remainder[n]=divmod(top,available)
                alloc[n]+=whole
            left=budget-sum(alloc.values())
            for n in sorted(caps,key=lambda key:(-remainder[key],key))[:left]: alloc[n]+=1
        out[k]={"state":"ready","issues":[],"minimum":minimum,"population":total,"allocation":alloc}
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
