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
    fields(data,"schema as_of services copies")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError()
    at=day(data["as_of"]); policy={}; copies=defaultdict(list); seen=set(); ref=set()
    def bound(n,lo,hi):
        if type(n) is not int or not lo<=n<=hi: raise ValueError()
        return n
    for x in collection(data["services"]):
        fields(x,"id owner domain min_distinct max_age max_restore_minutes"); k=word(x["id"])
        if k in policy: raise ValueError()
        policy[k]=(word(x["owner"]),word(x["domain"]),bound(x["min_distinct"],1,64),bound(x["max_age"],0,3660),bound(x["max_restore_minutes"],1,1000000))
    if not isinstance(data["copies"],list) or len(data["copies"])>20000: raise ValueError()
    for x in data["copies"]:
        fields(x,"id service domain on restore_minutes receipt"); i=word(x["id"]); k=word(x["service"]); r=word(x["receipt"])
        if i in seen or r in ref or k not in policy: raise ValueError()
        seen.add(i); ref.add(r)
        copies[k].append((i,word(x["domain"]),day(x["on"]),bound(x["restore_minutes"],1,1000000),r))
    out={}
    for k,(owner,primary,required,age,duration) in sorted(policy.items()):
        eligible=defaultdict(list); excluded={}
        for i,domain,dt,minutos,r in sorted(copies[k]):
            issues=[]
            if domain==primary: issues.append("same-failure-domain")
            if dt>at: issues.append("future-observation")
            elif (at-dt).days>age: issues.append("stale-observation")
            if minutos>duration: issues.append("restore-time-exceeds-goal")
            if issues: excluded[i]=dict(issues=issues,receipt=r)
            else: eligible[domain].append(r)
        short=max(0,required-len(eligible))
        out[k]=dict(state="review" if short else "ready",owner=owner,minimum_distinct_domains=required,shortfall=short,
                    qualifying_domains=dict(sorted(eligible.items())),excluded_copies=excluded)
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
