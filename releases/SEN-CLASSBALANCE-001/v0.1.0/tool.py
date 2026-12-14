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
    fields(data,"schema prior_date current_date classes baseline current movements")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    earlier,later=day(data["prior_date"]),day(data["current_date"])
    if not earlier<later: raise ValueError("Invalid reconciliation window")
    classes={}
    for r in collection(data["classes"]):
        fields(r,"class steward")
        k=word(r["class"])
        if k in classes: raise ValueError("Duplicate asset class")
        classes[k]=word(r["steward"])
    def totals(sheet):
        m={}
        for row in collection(sheet):
            fields(row,"class units")
            k=word(row["class"]); n=row["units"]
            if k in m or k not in classes or type(n) is not int or not 0<=n<=1000000000: raise ValueError("Invalid snapshot count")
            m[k]=n
        return m
    old,new=totals(data["baseline"]),totals(data["current"])
    if not isinstance(data["movements"],list) or len(data["movements"])>20000: raise ValueError("Invalid movement list")
    net=Counter()
    issues=defaultdict(list)
    ids=set()
    for r in data["movements"]:
        fields(r,"receipt source destination units confirmed_by moved_on")
        k=word(r["receipt"])
        source,dest=r["source"],r["destination"]
        if source is not None: source=word(source)
        if dest is not None: dest=word(dest)
        n=r["units"]; date=day(r["moved_on"]); reviewer=word(r["confirmed_by"])
        if k in ids or source==dest or any(loc is not None and loc not in classes for loc in (source,dest)) or type(n) is not int or not 1<=n<=1000000000 or not earlier<date<=later: raise ValueError("Invalid movement receipt")
        ids.add(k)
        for loc in (source,dest):
            if loc is not None and reviewer==classes[loc]: issues[loc].append(k)
        if source is not None: net[source]-=n
        if dest is not None: net[dest]+=n
    result={}
    for k in sorted(classes):
        a,b=old.get(k),new.get(k)
        explained=a+net[k] if a is not None else None
        delta=b-explained if b is not None and explained is not None else None
        flags=[]
        if a is None or b is None: flags.append("missing_snapshot")
        if delta not in (None,0): flags.append("unexplained_difference")
        if explained is not None and explained<0: flags.append("below_zero_balance")
        if issues[k]: flags.append("steward_self_confirmation")
        result[k]={"state":"review" if flags else "ready","issues":flags,"baseline_units":a,"current_units":b,"recorded_net":net[k],"unexplained_delta":delta,"self_confirmed_receipts":sorted(issues[k])}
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
