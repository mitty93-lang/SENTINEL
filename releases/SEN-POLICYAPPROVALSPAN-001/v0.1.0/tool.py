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
    fields(data,"schema policies")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    out={}
    for r in collection(data["policies"]):
        fields(r,"id owner versions")
        key=word(r["id"])
        if key in out: raise ValueError("Duplicate policy")
        owner=word(r["owner"]); seen=set(); versions=[]
        issues=[]
        for v in collection(r["versions"]):
            fields(v,"revision effective through signed reviewer")
            revision=word(v["revision"])
            start,end=day(v["effective"]).toordinal(),day(v["through"]).toordinal()
            if revision in seen or start>end: raise ValueError("Invalid or duplicate version")
            seen.add(revision)
            reviewer=word(v["reviewer"]); signed=day(v["signed"]).toordinal()
            if signed>start: issues.append({"revision":revision,"code":"signed_after_effective"})
            if reviewer==owner: issues.append({"revision":revision,"code":"review_not_independent"})
            versions.append((start,end,revision))
        previous_end=None; gaps=0
        for start,end,revision in sorted(versions):
            if previous_end is not None:
                if start<=previous_end: issues.append({"revision":revision,"code":"overlap"})
                if start>previous_end+1:
                    issues.append({"revision":revision,"code":"documented_gap"})
                    gaps+=start-previous_end-1
            previous_end=max(previous_end or end,end)
        out[key]={"state":"review" if issues else "ready","issues":issues,"internal_gap_days":gaps}
    return out

def main():
    parser=argparse.ArgumentParser(description="Review dated administrative policy approval continuity.")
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
