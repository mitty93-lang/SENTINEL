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
    fields(data,"schema profiles")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    def positive(x):
        if type(x) is not int or not 1<=x<=43200: raise ValueError("Invalid duration")
        return x
    out={}
    for row in collection(data["profiles"]):
        fields(row,"id maximum_idle_minutes maximum_absolute_minutes evidence")
        k=word(row["id"]); idle=positive(row["maximum_idle_minutes"]); absolute=positive(row["maximum_absolute_minutes"])
        if k in out or idle>absolute: raise ValueError("Duplicate profile or reversed policy")
        r=row["evidence"]; issues=[]
        if r is None: issues.append("evidence_missing")
        else:
            fields(r,"idle_minutes absolute_minutes reauthentication_on_absolute_expiry")
            observed=[]
            for field,maximum in (("idle_minutes",idle),("absolute_minutes",absolute)):
                value=r[field]
                if value is None: issues.append(field+"_unknown"); observed.append(None)
                elif positive(value)>maximum: issues.append(field+"_above_policy"); observed.append(value)
                else: observed.append(value)
            if all(x is not None for x in observed) and observed[0]>observed[1]:
                issues.append("observed_idle_exceeds_absolute")
            flag=r["reauthentication_on_absolute_expiry"]
            if flag is None: issues.append("reauthentication_unknown")
            elif type(flag) is not bool: raise ValueError("Invalid reauthentication declaration")
            elif not flag: issues.append("reauthentication_not_declared")
        out[k]={"state":"review" if issues else "ready","issues":issues}
    return out

def main():
    parser=argparse.ArgumentParser(description="SessionBoundReceipt: offline evidence review.")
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
