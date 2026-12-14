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
    fields(data,"schema as_of stages cases")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError()
    at=day(data["as_of"]); policy={}
    for x in collection(data["stages"]):
        fields(x,"id owners"); k=word(x["id"]); owner=x["owners"]
        if k in policy or not isinstance(owner,list) or not 1<=len(owner)<=64: raise ValueError()
        policy[k]={word(v) for v in owner}
    out={}; all_refs=set()
    for x in collection(data["cases"]):
        fields(x,"id events"); i=word(x["id"]); events={}; flags=[]
        if i in out or not isinstance(x["events"],list) or len(x["events"])>2000: raise ValueError()
        for r in x["events"]:
            fields(r,"stage actor on receipt"); stage=word(r["stage"]); who=word(r["actor"]); dt=day(r["on"]); rec=word(r["receipt"])
            if stage not in policy or rec in all_refs: raise ValueError()
            all_refs.add(rec)
            if dt<=at: events.setdefault(stage,[]).append((dt,who,rec))
        latest=None; reviewers=set(); used=[]
        for stage,owners in policy.items():
            e=events.get(stage,[])
            if not e: flags.append(dict(stage=stage,issue="missing-stage-receipt")); continue
            if len(e)!=1: flags.append(dict(stage=stage,issue="ambiguous-stage-receipts")); continue
            dt,who,receipt=e[0]; used.append(receipt)
            if who not in owners: flags.append(dict(stage=stage,issue="role-not-listed"))
            if who in reviewers: flags.append(dict(stage=stage,issue="review-role-reused"))
            if latest is not None and dt<latest: flags.append(dict(stage=stage,issue="stage-out-of-order"))
            reviewers.add(who); latest=dt if latest is None else max(latest,dt)
        out[i]=dict(state="review" if flags else "ready",blockers=flags,receipt_ids=used)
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
