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
    fields(data,"schema workloads")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    def fixed(x, replicas):
        if type(x) is int and 0<=x<=10000: return x
        if isinstance(x,str) and re.fullmatch(r"(?:0|[1-9][0-9]?|100)%",x):
            return (int(x[:-1])*replicas+99)//100
        raise ValueError("Invalid disruption budget")
    out={}
    for w in collection(data["workloads"]):
        if not isinstance(w,dict) or len(set(w)&{"maxUnavailable","minAvailable"})!=1:
            raise ValueError("Expected exactly one budget field")
        mode="maxUnavailable" if "maxUnavailable" in w else "minAvailable"
        fields(w,"id replicas min_healthy "+mode)
        k=word(w["id"]); count=w["replicas"]; policy=w["min_healthy"]
        if k in out or type(count) is not int or type(policy) is not int or not 1<=policy<=count<=10000:
            raise ValueError("Invalid workload or policy")
        val=fixed(w[mode],count)
        target=max(0,count-val) if mode=="maxUnavailable" else val
        issues=[]
        if target<policy: issues.append("budget_below_floor")
        if target>count: issues.append("budget_exceeds_replicas")
        out[k]={"state":"review" if issues else "ready","issues":issues,
                "declared_replicas":count,"computed_target_healthy":target,"policy_floor":policy}
    return out

def main():
    parser=argparse.ArgumentParser(description="DisruptionFloorReview: offline evidence review.")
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
