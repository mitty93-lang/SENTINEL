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
    fields(data,"schema as_of routes cases handoffs")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    as_of=day(data["as_of"])
    routes={}
    for r in collection(data["routes"]):
        fields(r,"route review_within_days owner")
        k=word(r["route"]); n=r["review_within_days"]
        if k in routes or type(n) is not int or not 0<=n<=90: raise ValueError("Invalid review route")
        routes[k]=(n,word(r["owner"]))
    cases={}
    for c in collection(data["cases"]):
        fields(c,"case route opened_on release")
        k,r=word(c["case"]),word(c["route"])
        d=day(c["opened_on"])
        if k in cases or r not in routes or d>as_of: raise ValueError("Invalid case export")
        cases[k]=(r,d,word(c["release"]))
    recorded={}
    for h in collection(data["handoffs"]):
        fields(h,"case release decision_on reviewer decision")
        k=word(h["case"])
        d=day(h["decision_on"])
        if k in recorded or k not in cases or not cases[k][1]<=d<=as_of or h["decision"] not in ("released","withheld","reopened"): raise ValueError("Invalid handoff receipt")
        recorded[k]=(word(h["release"]),d,word(h["reviewer"]),h["decision"])
    result={}
    for k,(r,start,release) in cases.items():
        limit,owner=routes[r]
        h=recorded.get(k)
        issues=[]
        elapsed=((h[1] if h else as_of)-start).days
        if h is None: issues.append("decision_overdue" if elapsed>limit else "decision_pending")
        else:
            if elapsed>limit: issues.append("decision_late")
            if h[0]!=release: issues.append("release_mismatch")
            if h[2]==owner: issues.append("reviewer_is_route_owner")
            if h[3]=="reopened": issues.append("case_reopened")
        result[k]={"state":"review" if issues else "ready","issues":issues,"review_elapsed_days":elapsed,"decision":h[3] if h else None}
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
