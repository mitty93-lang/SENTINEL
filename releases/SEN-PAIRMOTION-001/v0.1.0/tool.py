# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Compare matched defensive assessment coverage snapshots."""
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

from fractions import Fraction

def parse(record,age):
    fields(record,"on controls")
    when=day(record["on"]); rows=record["controls"]
    if not isinstance(rows,list) or not 1<=len(rows)<=20000:
        raise ValueError("Expected 1–20000 assessment records")
    states={}
    for row in rows:
        fields(row,"id scope method status observed evidence")
        k=word(row["id"]),word(row["scope"]),word(row["method"])
        s=row["status"]
        observed=None if row["observed"] is None else day(row["observed"])
        evidence=None if row["evidence"] is None else word(row["evidence"])
        if k in states or s not in ("covered","not-covered","unassessed"):
            raise ValueError("Duplicate comparison key or invalid status")
        if s=="unassessed":
            if observed is not None or evidence is not None:
                raise ValueError("Unassessed record must not claim evidence")
        elif observed is None or evidence is None or observed>when:
            raise ValueError("An assessed result requires a valid observation and evidence label")
        elif (when-observed).days>age:
            s="stale"
        states[k]=s
    return when,states

def audit(data):
    fields(data,"schema max_evidence_days before after")
    if type(data["schema"]) is not int or data["schema"]!=1:
        raise ValueError("Expected schema 1")
    age=data["max_evidence_days"]
    if type(age) is not int or not 0<=age<=3660:
        raise ValueError("Invalid freshness limit")
    a,left=parse(data["before"],age); b,right=parse(data["after"],age)
    if a>=b:
        raise ValueError("Before date must precede after date")
    valid=("covered","not-covered")
    counts=Counter(); pairs=[]; complete=before=after=0
    for key in sorted(left.keys()|right.keys()):
        p=left.get(key); q=right.get(key)
        if p is None:
            status="added"
        elif q is None:
            status="removed"
        elif p not in valid or q not in valid:
            status="not-comparable"
        else:
            complete+=1; before+=p=="covered"; after+=q=="covered"
            status=("gained" if q=="covered" else "lost") if p!=q else "unchanged"
        counts[status]+=1
        pairs.append(dict(id=key[0],scope=key[1],method=key[2],before=p,after=q,comparison=status))
    return dict(matched_evidence_pairs=complete,before_covered=before,after_covered=after,
                coverage_change_fraction=str(Fraction(after-before,complete)) if complete else None,
                counts=dict(counts),results=pairs)

def main():
    p=argparse.ArgumentParser(description=__doc__,epilog=CREDIT)
    p.add_argument("snapshots",type=Path); a=p.parse_args()
    print(CREDIT,file=sys.stderr)
    try:
        data,digest=read(a.snapshots); result=audit(data)
    except (ValueError,OSError,RecursionError) as exc:
        print(f"Invalid snapshots: {exc}",file=sys.stderr)
        return 2
    result["input_sha256"]=digest
    print(json.dumps(result,sort_keys=True,indent=2))
    return int(not result["matched_evidence_pairs"])

if __name__=="__main__":
    sys.exit(main())
