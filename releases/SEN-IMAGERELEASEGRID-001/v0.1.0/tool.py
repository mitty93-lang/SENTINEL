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
    fields(data,"schema as_of max_receipt_age required manifest receipts")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError()
    at=day(data["as_of"]); age=data["max_receipt_age"]
    if type(age) is not int or not 0<=age<=3660: raise ValueError()
    def parse(rows):
        out={}
        for x in collection(rows):
            fields(x,"platform digest"); k=word(x["platform"]); d=word(x["digest"],r"[0-9a-f]{64}")
            if k in out: raise ValueError()
            out[k]=d
        return out
    req,got=parse(data["required"]),parse(data["manifest"])
    if not isinstance(data["receipts"],list) or len(data["receipts"])>20000: raise ValueError()
    reviews=defaultdict(list); ids=set()
    for x in data["receipts"]:
        fields(x,"id platform digest on result"); i=word(x["id"]); k=word(x["platform"]); dt=day(x["on"]); d=word(x["digest"],r"[0-9a-f]{64}")
        if i in ids or k not in req or x["result"] not in ("approved","failed","incomplete"): raise ValueError()
        ids.add(i)
        if dt<=at: reviews[k].append((dt,i,d,x["result"]))
    out={}
    for k in sorted(set(req)|set(got)):
        issues=[]; pool=reviews[k]; recent=max((x[0] for x in pool),default=None); eligible=[x for x in pool if x[0]==recent]
        if k not in req: issues.append("unexpected-platform")
        elif k not in got: issues.append("missing-platform")
        elif got[k]!=req[k]: issues.append("manifest-pin-mismatch")
        if k in req:
            if not eligible: issues.append("missing-validation")
            elif (at-recent).days>age: issues.append("stale-validation")
            else:
                if any(r[2]!=req[k] for r in eligible): issues.append("evidence-for-different-digest")
                if any(r[3]!="approved" for r in eligible): issues.append("validation-not-approved")
        out[k]=dict(state="review" if issues else "ready",issues=issues,expected_digest=req.get(k),recorded_digest=got.get(k),
                    selected_receipt_ids=sorted(x[1] for x in eligible))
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
