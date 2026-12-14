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
    fields(data,"schema as_of standards stores exceptions")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError()
    at=day(data["as_of"]); standards={}; stores={}; exceptions={}; receipt_ids=set(); per_store=defaultdict(set)
    def tags(x):
        if not isinstance(x,list) or len(x)>128: raise ValueError()
        r={word(v) for v in x}
        if len(r)!=len(x): raise ValueError()
        return r
    def days(n):
        if type(n) is not int or not 0<=n<=36600: raise ValueError()
        return n
    for x in collection(data["standards"]):
        fields(x,"id locations retention_days replica_required"); i=word(x["id"]); locations=tags(x["locations"])
        if i in standards or not locations or type(x["replica_required"]) is not bool: raise ValueError()
        standards[i]=(locations,days(x["retention_days"]),x["replica_required"])
    for x in collection(data["stores"]):
        fields(x,"id owner standard retention_days primary replicas"); i=word(x["id"]); s=word(x["standard"])
        if i in stores or s not in standards: raise ValueError()
        stores[i]=(word(x["owner"]),s,days(x["retention_days"]),word(x["primary"]),tags(x["replicas"]))
    if not isinstance(data["exceptions"],list) or len(data["exceptions"])>20000: raise ValueError()
    for x in data["exceptions"]:
        fields(x,"store issue region receipt start end")
        k=word(x["store"]); issue=word(x["issue"]); region=word(x["region"]); r=word(x["receipt"]); a=day(x["start"]); b=day(x["end"])
        slot=(k,issue,region)
        if k not in stores or issue!="region-outside-policy" or slot in exceptions or r in receipt_ids or a>b: raise ValueError()
        receipt_ids.add(r); exceptions[slot]=(a,b,r); per_store[k].add(r)
    out={}
    for k,(owner,policy,n,primary,replicas) in sorted(stores.items()):
        allowed,max_age,req=standards[policy]; blockers=[]; used=[]
        if n>max_age: blockers.append(dict(issue="retention-above-limit",recorded=n,maximum=max_age))
        if req and not replicas: blockers.append(dict(issue="required-replica-not-recorded"))
        for region in sorted(({primary}|replicas)-allowed):
            exc=exceptions.get((k,"region-outside-policy",region))
            if exc and exc[0]<=at<=exc[1]: used.append(exc[2])
            else: blockers.append(dict(issue="region-outside-policy",region=region))
        unused=sorted(per_store[k]-set(used))
        out[k]=dict(state="review" if blockers else "ready",owner=owner,policy=policy,blockers=blockers,
                    applied_exceptions=used,unused_exceptions=unused)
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
