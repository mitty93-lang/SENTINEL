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
    fields(data,"schema as_of groups components receipts")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    as_of=day(data["as_of"])
    groups={}
    for g in collection(data["groups"]):
        fields(g,"group checkpoints")
        k=word(g["group"])
        cps=[word(c) for c in collection(g["checkpoints"])]
        if k in groups or len(cps)!=len(set(cps)): raise ValueError("Duplicate group or checkpoint")
        groups[k]=set(cps)
    components={}
    for c in collection(data["components"]):
        fields(c,"component revision group author changed_on")
        k,g=word(c["component"]),word(c["group"])
        date=day(c["changed_on"])
        if k in components or g not in groups or date>as_of: raise ValueError("Invalid component")
        components[k]=(word(c["revision"]),g,word(c["author"]),date)
    if sum(len(groups[v[1]]) for v in components.values())>200000: raise ValueError("Review exceeds 200000 checkpoints")
    records={}
    for r in collection(data["receipts"]):
        fields(r,"component revision checkpoint reviewer recorded_on status")
        k,p=word(r["component"]),word(r["checkpoint"])
        when=day(r["recorded_on"])
        if k not in components or p not in groups[components[k][1]] or (k,p) in records or when>as_of or r["status"] not in ("reviewed","hold","waived"): raise ValueError("Invalid review receipt")
        records[k,p]=(word(r["revision"]),word(r["reviewer"]),when,r["status"])
    result={}
    for k,(rev,g,author,date) in sorted(components.items()):
        issues={}
        for p in sorted(groups[g]):
            r=records.get((k,p)); flags=[]
            if r is None: flags.append("receipt_missing")
            else:
                if r[0]!=rev: flags.append("wrong_revision")
                if r[1]==author: flags.append("self_review")
                if r[2]<date: flags.append("receipt_before_change")
                if r[3]!="reviewed": flags.append(r[3])
            if flags: issues[p]=flags
        result[k]={"state":"review" if issues else "ready","checkpoint_count":len(groups[g]),"revision":rev,"checkpoint_issues":issues}
    return result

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
