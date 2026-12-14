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
    fields(data,"schema days families reports")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    days=[day(v) for v in collection(data["days"])]
    if days!=sorted(set(days)) or (days[-1]-days[0]).days+1!=len(days): raise ValueError("Days must be contiguous and sorted")
    allowed=set(days)
    families={}
    for f in collection(data["families"]):
        fields(f,"family minimum_triage max_benign_percent minimum_decided_percent")
        k=word(f["family"])
        n,p,q=(f[v] for v in ("minimum_triage","max_benign_percent","minimum_decided_percent"))
        if k in families or any(type(v) is not int for v in (n,p,q)) or not 1<=n<=1000000 or not 0<=p<=100 or not 0<=q<=100: raise ValueError("Invalid family thresholds")
        families[k]=(n,p,q)
    counts=defaultdict(dict)
    for r in collection(data["reports"]):
        fields(r,"day family received benign requires_review undecided")
        k=word(r["family"]); t=day(r["day"])
        vals=[r[v] for v in ("received","benign","requires_review","undecided")]
        if k not in families or t not in allowed or t in counts[k] or any(type(v) is not int or not 0<=v<=1000000000 for v in vals) or sum(vals[1:])!=vals[0]: raise ValueError("Invalid aggregate or duplicate day")
        counts[k][t]=vals
    if len(families)*len(days)>200000: raise ValueError("Review matrix exceeds 200000 cells")
    out={}
    for k,(floor,max_benign,min_decided) in sorted(families.items()):
        observed=counts[k]
        gaps=sorted(allowed-observed.keys())
        total,benign,review,undecided=(sum(v[i] for v in observed.values()) for i in range(4))
        decided=benign+review
        issues=[]
        if gaps: issues.append("missing_days")
        if decided<floor: issues.append("triage_sample_too_small")
        if decided and 100*benign>max_benign*decided: issues.append("benign_share_above_budget")
        if total and 100*decided<min_decided*total: issues.append("decision_share_below_policy")
        out[k]={"state":"review" if issues else "ready","issues":issues,"missing_days":[d.isoformat() for d in gaps],"aggregate":{"received":total,"decided":decided,"benign":benign,"requires_review":review,"undecided":undecided},"benign_share_of_decided":round(benign/decided,6) if decided else None}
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
