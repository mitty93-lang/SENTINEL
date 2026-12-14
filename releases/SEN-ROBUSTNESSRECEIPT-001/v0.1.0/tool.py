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
    fields(data,"schema criteria reference candidate")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    rules={}
    for row in collection(data["criteria"]):
        fields(row,"case group expected allowed_ms")
        case=word(row["case"]); group=word(row["group"])
        if case in rules or row["expected"] not in ("accepted","rejected") or type(row["allowed_ms"]) is not int or not 1<=row["allowed_ms"]<=3600000: raise ValueError("Invalid criterion")
        rules[case]=(group,row["expected"],row["allowed_ms"])
    def runs(records):
        out={}
        for row in collection(records):
            fields(row,"case result duration_ms")
            k=word(row["case"]); ms=row["duration_ms"]
            if k not in rules or k in out or row["result"] not in ("accepted","rejected","skipped") or type(ms) is not int or not 0<=ms<=3600000: raise ValueError("Invalid result or duplicate case")
            out[k]=(row["result"],ms)
        return out
    ref,cand=runs(data["reference"]),runs(data["candidate"])
    out={}
    for k,(group,expected,limit) in sorted(rules.items()):
        a,b=ref.get(k),cand.get(k)
        flags=[]
        if b is None: flags.append("candidate_missing")
        else:
            if b[0]!=expected: flags.append("candidate_outcome")
            if b[1]>limit: flags.append("candidate_duration")
        if a is None: flags.append("reference_missing")
        return_case={"state":"review" if flags else "ready","issues":flags,"group":group,"reference":a,"candidate":b}
        if a and b:
            return_case["result_changed"]=a[0]!=b[0]
            return_case["duration_delta_ms"]=b[1]-a[1]
        out[k]=return_case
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
