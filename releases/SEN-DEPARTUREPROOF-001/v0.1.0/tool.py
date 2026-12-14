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
    fields(data,"schema as_of systems departures evidence")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    as_of=day(data["as_of"])
    limits={}
    for s in collection(data["systems"]):
        fields(s,"system close_within_days")
        k=word(s["system"])
        n=s["close_within_days"]
        if k in limits or type(n) is not int or not 0<=n<=90: raise ValueError("Invalid system policy")
        limits[k]=n
    expected={}
    departures={}
    for d in collection(data["departures"]):
        fields(d,"departure departed_on lifecycle_owner systems")
        k=word(d["departure"])
        t=day(d["departed_on"])
        if k in departures or t>as_of: raise ValueError("Invalid departure")
        systems=[word(s) for s in collection(d["systems"])]
        if len(systems)!=len(set(systems)) or not set(systems)<=limits.keys(): raise ValueError("Invalid system assignments")
        departures[k]=systems
        for s in systems: expected[(k,s)]=(t,word(d["lifecycle_owner"]))
    receipts=defaultdict(dict)
    seen=set()
    for r in collection(data["evidence"]):
        fields(r,"receipt departure system action on reviewer")
        rid=word(r["receipt"])
        pair=word(r["departure"]),word(r["system"])
        kind=word(r["action"])
        t=day(r["on"])
        if rid in seen or pair not in expected or kind not in ("closed","verified") or kind in receipts[pair] or t>as_of: raise ValueError("Unbound or duplicate evidence")
        seen.add(rid)
        receipts[pair][kind]=(t,word(r["reviewer"]))
    result={}
    for k,systems in departures.items():
        reports={}
        for s in sorted(systems):
            pair=k,s
            started,owner=expected[pair]
            elapsed=(as_of-started).days
            limit=limits[s]
            r=receipts[pair]
            done=r.get("closed")
            proof=r.get("verified")
            issues=[]
            if not done: issues.append("closure_overdue" if elapsed>limit else "closure_pending")
            elif done[0]<started: issues.append("closure_before_departure")
            elif (done[0]-started).days>limit: issues.append("closure_after_deadline")
            if not proof: issues.append("verification_missing")
            elif not done or proof[0]<done[0]: issues.append("verification_before_closure")
            elif proof[1] in (owner,done[1]): issues.append("verification_not_independent")
            reports[s]={"issues":issues,"close_within_days":limit,"closure_days":(done[0]-started).days if done else None}
        result[k]={"state":"review" if any(r["issues"] for r in reports.values()) else "ready","systems":reports}
    return result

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
