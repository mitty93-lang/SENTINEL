# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Reconcile pre-existing documented publication visibility labels."""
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

def rows(x,key,n,minimum):
    v=x[key]
    if not isinstance(v,list) or not minimum<=len(v)<=n:
        raise ValueError(f"Invalid {key} row count")
    return v
def audit(packet):
    fields(packet,"schema as_of max_age_days inventory approvals")
    if type(packet["schema"]) is not int or packet["schema"]!=1:
        raise ValueError("Expected schema 1")
    at=day(packet["as_of"]); age=packet["max_age_days"]
    if type(age) is not int or not 0<=age<=3660:
        raise ValueError("Invalid freshness")
    items={}
    for row in rows(packet,"inventory",20000,1):
        fields(row,"id label observed")
        key=word(row["id"]); label=row["label"]; when=day(row["observed"])
        if key in items or label not in ("published","organization-only","unlisted","unknown"):
            raise ValueError("Duplicate asset ID or unsupported visibility")
        items[key]=label,when
    approvals=defaultdict(list); ids=set()
    for a in rows(packet,"approvals",30000,0):
        fields(a,"asset id visibility starts ends")
        k=word(a["asset"]); aid=word(a["id"]); mode=a["visibility"]
        start,end=day(a["starts"]),day(a["ends"])
        if k not in items or aid in ids or start>end or mode not in ("published","unlisted"):
            raise ValueError("Invalid publication approval or unknown asset")
        ids.add(aid); approvals[k].append((start,end,mode,aid))
    out=[]; counts=Counter()
    for uid,(label,observed) in sorted(items.items()):
        issues=[]; verified=[]
        if observed>at:
            issues.append("observation-after-snapshot")
        else:
            if (at-observed).days>age:
                issues.append("stale-visibility")
            if label=="unknown":
                issues.append("unconfirmed-visibility")
            if label in ("published","unlisted"):
                relevant=[v for v in approvals[uid] if v[0]<=observed and at<=v[1] and v[2]==label]
                verified=sorted(v[3] for v in relevant)
                if not relevant:
                    issues.append("no-matching-continuous-approval")
        counts.update(issues)
        out.append(dict(id=uid,declared_visibility=label,observed=observed.isoformat(),approval_receipts=verified,issues=issues))
    return {"records":out,"reason_counts":dict(counts),"needs_review":sum(bool(r["issues"]) for r in out)}

def main():
    p=argparse.ArgumentParser(description=__doc__,epilog=CREDIT)
    p.add_argument("register",type=Path); a=p.parse_args()
    print(CREDIT,file=sys.stderr)
    try:
        data,digest=read(a.register); result=audit(data)
    except (OSError,ValueError,RecursionError) as exc:
        print(f"Invalid register: {exc}",file=sys.stderr)
        return 2
    result["input_sha256"]=digest
    print(json.dumps(result,sort_keys=True,indent=2))
    return int(bool(result["needs_review"]))
if __name__=="__main__":
    sys.exit(main())
