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
    fields(data,"schema as_of policies inventory observations")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError()
    at=day(data["as_of"]); versions={"tls12":12,"tls13":13}; policies={}; services={}; obs=defaultdict(list); seen=set()
    def n(v):
        if type(v) is not int or not 0<=v<=3660: raise ValueError()
        return v
    for x in collection(data["policies"]):
        fields(x,"id minimum min_certificate_days max_age_days"); i=word(x["id"]); floor=word(x["minimum"])
        if i in policies or floor not in versions: raise ValueError()
        policies[i]=versions[floor],n(x["min_certificate_days"]),n(x["max_age_days"])
    for x in collection(data["inventory"]):
        fields(x,"id owner policy"); k=word(x["id"]); p=word(x["policy"])
        if k in services or p not in policies: raise ValueError()
        services[k]=word(x["owner"]),p
    if not isinstance(data["observations"],list) or len(data["observations"])>20000: raise ValueError()
    future=Counter()
    for x in data["observations"]:
        fields(x,"id service on floor certificate_end"); i=word(x["id"]); k=word(x["service"]); dt=day(x["on"]); f=word(x["floor"]); expires=day(x["certificate_end"])
        if i in seen or k not in services or f not in versions: raise ValueError()
        seen.add(i)
        if dt<=at: obs[k].append((dt,i,versions[f],expires))
        else: future[k]+=1
    out={}
    for k,(owner,p) in sorted(services.items()):
        floor,reserve,age=policies[p]; recent=max((v[0] for v in obs[k]),default=None)
        latest=[v for v in obs[k] if v[0]==recent]; flags=[]; remaining=None
        if not latest: flags.append("missing-observation")
        elif len({v[2:] for v in latest})!=1: flags.append("conflicting-latest-observation")
        else:
            _,_,observed,end=latest[0]; remaining=(end-at).days
            if (at-recent).days>age: flags.append("stale-observation")
            if observed<floor: flags.append("protocol-floor-below-policy")
            if remaining<0: flags.append("recorded-certificate-expired")
            elif remaining<reserve: flags.append("renewal-window")
        out[k]=dict(state="review" if flags else "ready",owner=owner,issues=flags,days_until_certificate_end=remaining,
                    receipt_ids=sorted(v[1] for v in latest),future_observations=future[k])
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
