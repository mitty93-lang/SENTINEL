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
    fields(data,"schema as_of candidate baseline review_max_days requirements observations")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError()
    at=day(data["as_of"]); cand=word(data["candidate"]); base=word(data["baseline"]); age=data["review_max_days"]
    if cand==base or type(age) is not int or not 0<=age<=3660: raise ValueError()
    required={}; observed=defaultdict(list); seen=set()
    for x in collection(data["requirements"]):
        fields(x,"id min_total min_basis_points max_regression_basis_points")
        k=word(x["id"]); n=x["min_total"]; minimum=x["min_basis_points"]; allowance=x["max_regression_basis_points"]
        if k in required or any(type(v) is not int for v in (n,minimum,allowance)) or not 1<=n<=10**9 or not 0<=minimum<=10000 or not 0<=allowance<=10000: raise ValueError()
        required[k]=n,minimum,allowance
    if not isinstance(data["observations"],list) or len(data["observations"])>20000: raise ValueError()
    for x in data["observations"]:
        fields(x,"id metric version on passed total"); i=word(x["id"]); k=word(x["metric"]); v=word(x["version"]); dt=day(x["on"]); p=x["passed"]; n=x["total"]
        if i in seen or k not in required or v not in (base,cand) or type(p) is not int or type(n) is not int or not 0<=p<=n<=10**9: raise ValueError()
        seen.add(i)
        if dt<=at: observed[k,v].append((dt,i,p,n))
    out={}
    for k,(minimum,rate_limit,drop_limit) in sorted(required.items()):
        notes=[]; rates={}; evidence={}
        for v in (base,cand):
            pool=observed[k,v]
            if not pool: notes.append(v+":missing"); continue
            dt=max(x[0] for x in pool); latest=[x for x in pool if x[0]==dt]
            if len(latest)!=1: notes.append(v+":ambiguous"); continue
            _,i,p,n=latest[0]; evidence[v]=dict(receipt=i,on=dt.isoformat(),passed=p,total=n)
            if (at-dt).days>age: notes.append(v+":stale"); continue
            if n<minimum: notes.append(v+":insufficient-denominator"); continue
            rates[v]=Fraction(10000*p,n)
        if cand in rates and rates[cand]<rate_limit: notes.append("candidate-below-minimum")
        if cand in rates and base in rates and rates[base]-rates[cand]>drop_limit: notes.append("regression-over-limit")
        out[k]=dict(state="review" if notes else "ready",findings=notes,evidence=evidence,
                    exact_basis_points={v:str(r) for v,r in sorted(rates.items())})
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
