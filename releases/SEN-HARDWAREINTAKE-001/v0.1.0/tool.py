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
    fields(data,"schema as_of profiles lots receipts")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    as_of=day(data["as_of"])
    profiles={}
    for p in collection(data["profiles"]):
        fields(p,"profile minimum_sample checked_properties")
        k=word(p["profile"])
        n=p["minimum_sample"]
        props=[word(x) for x in collection(p["checked_properties"])]
        if k in profiles or type(n) is not int or not 1<=n<=10000 or len(props)!=len(set(props)): raise ValueError("Invalid inspection policy")
        profiles[k]=(n,set(props))
    lots={}
    for l in collection(data["lots"]):
        fields(l,"lot profile lot_size received_on custodian")
        k,p=word(l["lot"]),word(l["profile"])
        n,t=l["lot_size"],day(l["received_on"])
        if k in lots or p not in profiles or type(n) is not int or not 1<=n<=1000000 or t>as_of: raise ValueError("Invalid lot")
        lots[k]=(p,n,t,word(l["custodian"]))
    evidence=defaultdict(dict)
    for r in collection(data["receipts"]):
        fields(r,"lot unit observed_on examiner results")
        l,u=word(r["lot"]),word(r["unit"])
        t=day(r["observed_on"])
        if l not in lots or u in evidence[l] or t>as_of or t<lots[l][2]: raise ValueError("Invalid or duplicate receipt")
        results=r["results"]
        if not isinstance(results,dict) or not set(results)<=profiles[lots[l][0]][1] or any(v not in ("pass","fail","unverified") for v in results.values()): raise ValueError("Unknown property or disposition")
        evidence[l][u]=(word(r["examiner"]),results)
    result={}
    for l,(p,n,t,custodian) in lots.items():
        minimum,props=profiles[p]
        if len(evidence[l])>n: raise ValueError("More sample receipts than units")
        accepted=0
        exceptions={}
        for u,(examiner,checks) in sorted(evidence[l].items()):
            issues=[k+"_"+checks.get(k,"missing") for k in sorted(props) if checks.get(k)!="pass"]
            if examiner==custodian: issues.append("not_independent")
            if issues: exceptions[u]=issues
            else: accepted+=1
        threshold=min(minimum,n)
        result[l]={"state":"ready" if accepted>=threshold and not exceptions else "review","accepted_samples":accepted,"required_samples":threshold,"sampled":len(evidence[l]),"exceptions":exceptions}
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
