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
    fields(data,"schema as_of profiles classes observations")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError()
    at=day(data["as_of"]); profiles={}; cls={}; receipts=defaultdict(list); ignored=Counter(); seen=set()
    def bools(row):
        b,e=row["boot_protection"],row["encrypted_storage"]
        if type(b) is not bool or type(e) is not bool: raise ValueError()
        return b,e
    def integer(value,max_value):
        if type(value) is not int or not 0<=value<=max_value: raise ValueError()
        return value
    for x in collection(data["profiles"]):
        fields(x,"id boot_protection encrypted_storage min_revision max_age")
        k=word(x["id"]); b,e=bools(x)
        if k in profiles: raise ValueError()
        profiles[k]=b,e,integer(x["min_revision"],10**9),integer(x["max_age"],3660)
    for x in collection(data["classes"]):
        fields(x,"id owner profile"); k=word(x["id"]); p=word(x["profile"])
        if k in cls or p not in profiles: raise ValueError()
        cls[k]=word(x["owner"]),p
    if not isinstance(data["observations"],list) or len(data["observations"])>20000: raise ValueError()
    for x in data["observations"]:
        fields(x,"id class_id reviewer on boot_protection encrypted_storage revision")
        i=word(x["id"]); k=word(x["class_id"]); who=word(x["reviewer"]); dt=day(x["on"]); b,e=bools(x); rev=integer(x["revision"],10**9)
        if i in seen or k not in cls: raise ValueError()
        seen.add(i)
        if dt<=at and who!=cls[k][0]: receipts[k].append((dt,i,b,e,rev))
        else: ignored[k]+=1
    out={}
    for k,(owner,p) in sorted(cls.items()):
        boot,encrypted,min_rev,age=profiles[p]; pool=receipts[k]
        dt=max((r[0] for r in pool),default=None); latest=[x for x in pool if x[0]==dt]; issues=[]
        if not latest: issues.append("missing-independent-evidence")
        elif len({r[2:] for r in latest})!=1: issues.append("conflicting-latest-receipts")
        else:
            _,_,b,e,rev=latest[0]
            if (at-dt).days>age: issues.append("stale-evidence")
            if boot and not b: issues.append("boot-protection-not-observed")
            if encrypted and not e: issues.append("storage-encryption-not-observed")
            if rev<min_rev: issues.append("below-revision-baseline")
        out[k]=dict(state="review" if issues else "ready",owner=owner,profile=p,issues=issues,
                    selected_receipts=sorted(r[1] for r in latest),ignored_count=ignored[k])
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
