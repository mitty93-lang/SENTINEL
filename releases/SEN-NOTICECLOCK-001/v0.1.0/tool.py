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

def review(data):
    fields(data,"schema as_of entries")
    if type(data["schema"]) is not int or data["schema"]!=1:
        raise ValueError("Expected schema 1")
    cutoff=day(data["as_of"])
    records=data["entries"]
    if not isinstance(records,list) or not 1<=len(records)<=20000:
        raise ValueError("Expected 1–20000 entries")
    out={}; counts=Counter()
    for r in records:
        fields(r,"id received review_due release_approved released")
        k=word(r["id"]); start=day(r["received"]); due=day(r["review_due"])
        approval=None if r["release_approved"] is None else day(r["release_approved"])
        release=None if r["released"] is None else day(r["released"])
        if k in out or due<start or (approval and approval<start) or (release and release<start):
            raise ValueError("Duplicate ID or invalid dated record")
        if start>cutoff:
            status="future-receipt"
        elif release and release<=cutoff:
            status="released-with-recorded-approval" if approval and approval<=release else "released-without-timely-approval"
        elif approval and approval<=cutoff:
            status="approved-awaiting-release"
        elif due<cutoff:
            status="review-overdue"
        else:
            status="awaiting-review"
        counts[status]+=1
        out[k]={"id":k,"review_due":due.isoformat(),"status":status}
    return dict(entries=[out[k] for k in sorted(out)],counts=dict(counts),
                needs_review=counts["released-without-timely-approval"]+counts["review-overdue"])

def main():
    p=argparse.ArgumentParser(description="Track dated administrative disclosure milestones from redacted records.")
    p.add_argument("register",type=Path); a=p.parse_args()
    print(CREDIT,file=sys.stderr)
    try:
        data,digest=read(a.register); result=review(data)
    except (OSError,ValueError,RecursionError):
        print("Invalid disclosure register.",file=sys.stderr)
        return 2
    result["input_sha256"]=digest
    print(json.dumps(result,sort_keys=True,indent=2))
    return int(bool(result["needs_review"]))

if __name__=="__main__":
    sys.exit(main())
