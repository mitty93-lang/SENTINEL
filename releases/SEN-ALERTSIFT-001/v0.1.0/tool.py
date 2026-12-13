# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Summarize saved alert review evidence without detector data."""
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

from datetime import datetime,timezone
from math import ceil

def instant(v):
    v=word(v,r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z")
    return datetime.fromisoformat(v[:-1]).replace(tzinfo=timezone.utc)

def audit(data):
    fields(data,"schema start end records")
    if type(data["schema"]) is not int or data["schema"]!=1:
        raise ValueError("Expected schema 1")
    start,end=instant(data["start"]),instant(data["end"])
    if not 0<(end-start).total_seconds()<=366*86400:
        raise ValueError("Invalid review interval")
    items=data["records"]
    if not isinstance(items,list) or not 1<=len(items)<=20000:
        raise ValueError("Expected 1–20000 rows")
    allowed=("confirmed","dismissed","unresolved")
    queues=defaultdict(lambda:{"alerts":0,"future_reviews":0,"counts":Counter(),"lags":[],"evidenced":0,"verified_confirmed":0})
    seen=set(); excluded=0
    for r in items:
        fields(r,"id queue opened reviewed disposition evidence")
        uid=word(r["id"]); group=word(r["queue"])
        opened=instant(r["opened"])
        reviewed=None if r["reviewed"] is None else instant(r["reviewed"])
        evidence=None if r["evidence"] is None else word(r["evidence"])
        disp=r["disposition"]
        if uid in seen or disp not in allowed or (reviewed is not None and reviewed<opened):
            raise ValueError("Duplicate ID or invalid review")
        if reviewed is None and (disp!="unresolved" or evidence is not None):
            raise ValueError("Final disposition or evidence requires a review timestamp")
        seen.add(uid)
        if not start<=opened<end:
            excluded+=1
            continue
        q=queues[group]; q["alerts"]+=1
        if reviewed is None or reviewed>=end:
            q["future_reviews"]+=reviewed is not None
            q["counts"]["not-reviewed-in-window"]+=1
            continue
        q["counts"][disp]+=1
        q["lags"].append(int((reviewed-opened).total_seconds()))
        q["evidenced"]+=evidence is not None
        q["verified_confirmed"]+=(disp=="confirmed" and evidence is not None)
    results=[]
    for queue,q in sorted(queues.items()):
        l=sorted(q["lags"]); n=len(l)
        result=dict(queue=queue,alerts=q["alerts"],reviewed=n,reviewed_with_evidence=q["evidenced"],
                    reviewed_without_evidence=n-q["evidenced"],confirmed_with_evidence=q["verified_confirmed"],
                    future_reviews=q["future_reviews"],dispositions=dict(q["counts"]),
                    p50_review_seconds=l[ceil(n/2)-1] if n else None,
                    p95_review_seconds=l[ceil(n*95/100)-1] if n else None)
        results.append(result)
    return {"queues":results,"excluded_opened_outside_window":excluded,
            "included":sum(q["alerts"] for q in results)}

def main():
    p=argparse.ArgumentParser(description=__doc__,epilog=CREDIT); p.add_argument("evidence",type=Path)
    a=p.parse_args()
    print(CREDIT,file=sys.stderr)
    try:
        obj,digest=read(a.evidence); result=audit(obj)
    except (ValueError,OSError,RecursionError) as err:
        print(f"Invalid evidence: {err}",file=sys.stderr)
        return 2
    result["input_sha256"]=digest
    print(json.dumps(result,sort_keys=True,indent=2))
    return 0

if __name__=="__main__":
    sys.exit(main())
