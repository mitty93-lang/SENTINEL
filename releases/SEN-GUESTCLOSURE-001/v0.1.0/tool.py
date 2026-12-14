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
    fields(data,"schema as_of waiver_limit_days services receipts")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    today=day(data["as_of"])
    limit=data["waiver_limit_days"]
    if type(limit) is not int or not 0<=limit<=90: raise ValueError("Invalid extension limit")
    services={}
    for r in collection(data["services"]):
        fields(r,"service owner approved_from planned_close")
        k=word(r["service"])
        start,end=day(r["approved_from"]),day(r["planned_close"])
        if k in services or end<start or start>today: raise ValueError("Invalid approved service interval")
        services[k]=(word(r["owner"]),start,end)
    records=defaultdict(dict)
    for r in collection(data["receipts"]):
        fields(r,"service type recorded_on effective_to approver")
        k,kind=word(r["service"]),word(r["type"])
        recorded,end=day(r["recorded_on"]),day(r["effective_to"])
        if k not in services or kind not in ("closure","extension") or kind in records[k] or not services[k][1]<=recorded<=today or end<recorded: raise ValueError("Invalid receipt")
        if kind=="closure" and end>today: raise ValueError("Closure cannot be in the future")
        records[k][kind]=(recorded,end,word(r["approver"]))
    out={}
    for k,(owner,start,planned) in sorted(services.items()):
        issues=[]; deadline=planned
        ext=records[k].get("extension")
        closed=records[k].get("closure")
        if ext:
            valid=ext[0]<=planned and planned<ext[1] and (ext[1]-planned).days<=limit and ext[2]!=owner
            if valid: deadline=ext[1]
            else: issues.append("extension_invalid")
        state="open"
        if closed:
            state="closed"
            if closed[1]>deadline: issues.append("late_closure")
            if closed[2]==owner: issues.append("closure_not_independent")
            if ext and closed[1]<ext[0]: issues.append("extension_after_closure")
        elif today>deadline: issues.append("closure_overdue")
        out[k]={"state":"review" if issues else "ready","service_status":state,"effective_deadline":deadline.isoformat(),"issues":issues}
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
