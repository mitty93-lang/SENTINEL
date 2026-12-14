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
    fields(data,"candidate changed_paths rules reviews")
    rev=word(data["candidate"],r"[0-9a-f]{40}|[0-9a-f]{64}")
    def path(x):
        s=word(x,r"[A-Za-z0-9._-]+(?:/[A-Za-z0-9._-]+){0,24}")
        if len(s)>500 or any(p in (".","..") for p in s.split("/")): raise ValueError("Invalid local path label")
        return s
    rules={}
    for r in collection(data["rules"]):
        fields(r,"prefix owner")
        k=path(r["prefix"])
        if k in rules: raise ValueError("Duplicate scope")
        rules[k]=word(r["owner"])
    pathset=set()
    for p in collection(data["changed_paths"]):
        k=path(p)
        if k in pathset: raise ValueError("Duplicate changed path")
        pathset.add(k)
    reviews={}
    for r in collection(data["reviews"]):
        fields(r,"prefix candidate reviewer decision")
        k=path(r["prefix"])
        if k not in rules or k in reviews or r["decision"] not in ("approve","hold"): raise ValueError("Invalid review")
        reviews[k]=(word(r["candidate"],r"[0-9a-f]{40}|[0-9a-f]{64}"),word(r["reviewer"]),r["decision"])
    coverage=Counter()
    for p in pathset:
        bits=p.split("/")
        scope=next((prefix for i in range(len(bits),0,-1) if (prefix:="/".join(bits[:i])) in rules),"/unmatched")
        coverage[scope]+=1
    out={}
    for scope,count in sorted(coverage.items()):
        r=reviews.get(scope); issues=[]
        if scope not in rules: issues.append("no_owner_scope")
        elif not r: issues.append("review_missing")
        else:
            if r[0]!=rev: issues.append("review_other_candidate")
            if r[1]==rules[scope]: issues.append("review_not_independent")
            if r[2]=="hold": issues.append("review_held")
        out[scope]={"state":"review" if issues else "ready","changed_count":count,"issues":issues}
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
