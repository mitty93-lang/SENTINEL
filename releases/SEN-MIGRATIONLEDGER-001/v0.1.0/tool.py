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
    fields(data,"schema as_of policies services observations")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError()
    at=day(data["as_of"]); policy={}; services={}; reviews=defaultdict(list); ignored=Counter(); seen=set()
    for x in collection(data["policies"]):
        fields(x,"id from to deadline max_age_days"); k=word(x["id"]); a=word(x["from"]); b=word(x["to"]); n=x["max_age_days"]
        if k in policy or a==b or type(n) is not int or not 0<=n<=3660: raise ValueError()
        policy[k]=a,b,day(x["deadline"]),n
    for x in collection(data["services"]):
        fields(x,"id policy owner"); k=word(x["id"]); p=word(x["policy"])
        if k in services or p not in policy: raise ValueError()
        services[k]=p,word(x["owner"])
    if not isinstance(data["observations"],list) or len(data["observations"])>20000: raise ValueError()
    for x in data["observations"]:
        fields(x,"id service profile reviewer on"); i=word(x["id"]); k=word(x["service"]); dt=day(x["on"])
        profile=word(x["profile"]); who=word(x["reviewer"])
        if i in seen or k not in services: raise ValueError()
        seen.add(i)
        if dt<=at and who!=services[k][1]: reviews[k].append((dt,i,profile))
        else: ignored[k]+=1
    out={}
    for k,(p,owner) in sorted(services.items()):
        old,target,deadline,age=policy[p]; seen_at=max((v[0] for v in reviews[k]),default=None)
        rows=[r for r in reviews[k] if r[0]==seen_at]; profiles={r[2] for r in rows}
        if not rows: result="missing-independent-observation"
        elif len(profiles)!=1: result="conflicting-observations"
        elif (at-seen_at).days>age: result="stale-evidence"
        elif profiles=={target}: result="replacement-observed"
        elif profiles=={old}: result="migration-pending" if at<=deadline else "migration-overdue"
        else: result="unexpected-profile"
        out[k]=dict(state="ready" if result=="replacement-observed" else "review",status=result,owner=owner,
                    days_until_retirement=(deadline-at).days,receipt_ids=sorted(r[1] for r in rows),ignored_observations=ignored[k])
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
