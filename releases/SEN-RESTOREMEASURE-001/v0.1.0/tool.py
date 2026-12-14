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
    from datetime import datetime, timedelta
    fields(data,"schema drills evidence")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    def stamp(x):
        x=word(x,r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z")
        return datetime.fromisoformat(x[:-1]+"+00:00")
    drills={}
    for p in collection(data["drills"]):
        fields(p,"drill owner rto_seconds rpo_seconds")
        k=word(p["drill"]); bounds=(p["rto_seconds"],p["rpo_seconds"])
        if k in drills or any(type(v) is not int or not 0<=v<=10**9 for v in bounds): raise ValueError("Invalid drill objective")
        drills[k]=(word(p["owner"]),bounds)
    roles=("interruption","restorable_point","recovery_verified")
    seen=defaultdict(dict)
    for p in collection(data["evidence"]):
        fields(p,"drill kind observed_utc reviewer")
        k=word(p["drill"]); r=word(p["kind"])
        if k not in drills or r not in roles or r in seen[k]: raise ValueError("Invalid or duplicate receipt")
        seen[k][r]=(stamp(p["observed_utc"]),word(p["reviewer"]))
    out={}
    for k,(owner,(rto,rpo)) in drills.items():
        r=seen[k]; issues=[]; duration=loss=None
        for role in roles:
            if role not in r: issues.append(role+"_missing")
        if "recovery_verified" in r and r["recovery_verified"][1]==owner: issues.append("verification_not_independent")
        if all(role in r for role in roles):
            start,point,end=(r[x][0] for x in roles)
            if not point<=start<=end: issues.append("inconsistent_timestamps")
            else:
                duration=(end-start)//timedelta(seconds=1)
                loss=(start-point)//timedelta(seconds=1)
                if duration>rto: issues.append("rto_exceeded")
                if loss>rpo: issues.append("rpo_exceeded")
        out[k]={"state":"review" if issues else "ready","issues":issues,"observed_restore_seconds":duration,"restored_point_age_seconds":loss}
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
