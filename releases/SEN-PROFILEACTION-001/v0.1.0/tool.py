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
    fields(data,"schema as_of target current actions")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    today=day(data["as_of"])
    target={}
    for r in collection(data["target"]):
        fields(r,"outcome owner priority evidence_age_days")
        k=word(r["outcome"]); n=r["evidence_age_days"]
        if k in target or r["priority"] not in ("high","medium","low") or type(n) is not int or not 1<=n<=365: raise ValueError("Invalid target outcome")
        target[k]=(word(r["owner"]),r["priority"],n)
    def optional(rows):
        if not isinstance(rows,list) or len(rows)>20000: raise ValueError("Invalid record list")
        return rows
    current={}
    for r in optional(data["current"]):
        fields(r,"outcome evidence_id observed_on status")
        k=word(r["outcome"]); t=day(r["observed_on"])
        if k not in target or k in current or t>today or r["status"] not in ("achieved","partial","not-met"): raise ValueError("Invalid current outcome")
        current[k]=(word(r["evidence_id"]),t,r["status"])
    work={}
    ids=set()
    for r in optional(data["actions"]):
        fields(r,"outcome action owner due_on")
        k=word(r["outcome"]); act=word(r["action"]); t=day(r["due_on"])
        if k not in target or k in work or act in ids: raise ValueError("Invalid action")
        ids.add(act)
        work[k]=(act,word(r["owner"]),t)
    out={}
    for k,(owner,priority,max_age) in sorted(target.items()):
        issues=[]
        r=current.get(k); a=work.get(k)
        if not r: issues.append("evidence_absent")
        else:
            if r[2]!="achieved": issues.append(r[2])
            if (today-r[1]).days>max_age: issues.append("evidence_stale")
        if issues:
            if not a: issues.append("action_missing")
            else:
                if a[1]!=owner: issues.append("action_owner_mismatch")
                if a[2]<today: issues.append("action_overdue")
        out[k]={"state":"review" if issues else "ready","priority":priority,"issues":issues,"action":a[0] if a else None,"evidence":r[0] if r else None}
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
