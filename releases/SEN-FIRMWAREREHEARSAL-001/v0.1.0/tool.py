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
    fields(data,"schema as_of release max_report_age stages observations")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError()
    at=day(data["as_of"]); release=word(data["release"]); age=data["max_report_age"]
    if type(age) is not int or not 0<=age<=3660: raise ValueError()
    phases={}; evidence=defaultdict(list); excluded=Counter(); seen=set()
    def integer(n,lo,hi):
        if type(n) is not int or not lo<=n<=hi: raise ValueError()
        return n
    for x in collection(data["stages"]):
        fields(x,"id previous minimum_observed min_success_basis_points"); k=word(x["id"])
        p=None if x["previous"] is None else word(x["previous"])
        if k in phases or (p is not None and p not in phases): raise ValueError()
        phases[k]=p,integer(x["minimum_observed"],1,10**9),integer(x["min_success_basis_points"],0,10000)
    if not isinstance(data["observations"],list) or len(data["observations"])>20000: raise ValueError()
    for x in data["observations"]:
        fields(x,"id release stage on observed succeeded rollback_verified"); i=word(x["id"]); v=word(x["release"]); k=word(x["stage"])
        dt=day(x["on"]); n=integer(x["observed"],0,10**9); p=integer(x["succeeded"],0,n); rb=x["rollback_verified"]
        if i in seen or k not in phases or type(rb) is not bool: raise ValueError()
        seen.add(i)
        if v!=release or dt>at: excluded[k]+=1
        else: evidence[k].append((dt,i,n,p,rb))
    out={}
    for k,(pre,minimum,threshold) in phases.items():
        rows=evidence[k]; dt=max((r[0] for r in rows),default=None); latest=[r for r in rows if r[0]==dt]
        blockers=[]; ratio=None
        if not latest: blockers.append("missing-current-release-evidence")
        elif len({r[2:] for r in latest})!=1: blockers.append("conflicting-latest-evidence")
        else:
            _,_,n,p,rb=latest[0]
            if (at-dt).days>age: blockers.append("stale-evidence")
            if not rb: blockers.append("rollback-verification-not-recorded")
            if n<minimum: blockers.append("insufficient-observed-count")
            else:
                rate=Fraction(10000*p,n); ratio=str(rate)
                if rate<threshold: blockers.append("success-rate-below-threshold")
        if pre is not None:
            if out[pre]["state"]!="ready": blockers.append("predecessor-not-ready")
            elif dt is not None and out[pre]["review_date"]>dt.isoformat(): blockers.append("observation-predates-predecessor-evidence")
        out[k]=dict(state="review" if blockers else "ready",issues=blockers,exact_success_basis_points=ratio,
                    receipt_ids=sorted(r[1] for r in latest),review_date=dt.isoformat() if dt is not None else None,
                    excluded_records=excluded[k])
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
