# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Reconcile independent post-change remediation receipts."""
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

HEX=r"[0-9a-f]{64}"
def rows(x,key,n,minimum):
    v=x[key]
    if not isinstance(v,list) or not minimum<=len(v)<=n:
        raise ValueError(f"Invalid {key} row count")
    return v
def audit(packet):
    fields(packet,"schema as_of implemented sha256 implementer cohorts receipts")
    if type(packet["schema"]) is not int or packet["schema"]!=1:
        raise ValueError("Expected schema 1")
    asof=day(packet["as_of"]); impl=day(packet["implemented"])
    owner=word(packet["implementer"]); want=word(packet["sha256"],HEX)
    if asof<impl:
        raise ValueError("Snapshot predates declared implementation")
    rules={}
    for row in rows(packet,"cohorts",20000,1):
        fields(row,"id max_age_days")
        key=word(row["id"]); age=row["max_age_days"]
        if key in rules or type(age) is not int or not 0<=age<=3660:
            raise ValueError("Duplicate cohort or invalid freshness threshold")
        rules[key]=age
    seen=set(); by=defaultdict(list); excluded=Counter()
    for row in rows(packet,"receipts",30000,0):
        fields(row,"id cohort reviewer reviewed sha256 outcome")
        eid=word(row["id"]); key=word(row["cohort"]); who=word(row["reviewer"])
        when=day(row["reviewed"]); digest=word(row["sha256"],HEX); result=row["outcome"]
        if eid in seen or key not in rules or result not in ("verified","failed","unconfirmed"):
            raise ValueError("Duplicate receipt or invalid linked observation")
        seen.add(eid)
        if when<impl:
            excluded["before-implementation"]+=1
        elif when>asof:
            excluded["after-snapshot"]+=1
        elif who==owner:
            excluded["not-independent"]+=1
        else:
            by[key].append((when,eid,digest,result))
    report=[]; counts=Counter()
    for k,age in sorted(rules.items()):
        items=by[k]
        latest=max((v[0] for v in items),default=None)
        chosen=sorted(v for v in items if v[0]==latest)
        statuses={v[3] for v in chosen}
        if latest is None:
            state="missing-independent-evidence"
        elif any(v[2]!=want for v in chosen):
            state="digest-mismatch"
        elif len(statuses)>1:
            state="conflicting"
        elif (asof-latest).days>age:
            state="stale"
        else:
            state=next(iter(statuses))
        counts[state]+=1
        report.append(dict(id=k,status=state,latest_date=latest.isoformat() if latest else None,
                           receipt_ids=[v[1] for v in chosen]))
    return {"cohorts":report,"counts":dict(counts),"excluded_receipts":dict(excluded),
            "requires_review":len(report)-counts["verified"]}
def main():
    p=argparse.ArgumentParser(description=__doc__,epilog=CREDIT)
    p.add_argument("verification",type=Path); a=p.parse_args()
    print(CREDIT,file=sys.stderr)
    try:
        data,digest=read(a.verification); result=audit(data)
    except (OSError,ValueError,RecursionError) as exc:
        print(f"Invalid remediation packet: {exc}",file=sys.stderr)
        return 2
    result["input_sha256"]=digest
    print(json.dumps(result,sort_keys=True,indent=2))
    return int(bool(result["requires_review"]))
if __name__=="__main__":
    sys.exit(main())
