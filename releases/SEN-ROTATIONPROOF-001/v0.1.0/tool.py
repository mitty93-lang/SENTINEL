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
    fields(data,"schema as_of policies rotations stages")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    as_of=day(data["as_of"])
    policies={}
    for p in collection(data["policies"]):
        fields(p,"profile min_overlap_days max_retire_days")
        k=word(p["profile"])
        lo,hi=p["min_overlap_days"],p["max_retire_days"]
        if k in policies or type(lo) is not int or type(hi) is not int or not 0<=lo<=hi<=365: raise ValueError("Invalid overlap policy")
        policies[k]=(lo,hi)
    rotations={}
    generations=set()
    for r in collection(data["rotations"]):
        fields(r,"rotation profile previous_generation next_generation")
        k=word(r["rotation"])
        p=word(r["profile"])
        old,new=word(r["previous_generation"]),word(r["next_generation"])
        if k in rotations or p not in policies or old==new or (p,new) in generations: raise ValueError("Invalid or duplicate rotation")
        generations.add((p,new))
        rotations[k]=(p,old,new)
    stages=defaultdict(dict)
    for s in collection(data["stages"]):
        fields(s,"rotation stage generation observed_on reviewer")
        k,kind=word(s["rotation"]),word(s["stage"])
        if k not in rotations or kind not in ("introduced","switched","retired","attested") or kind in stages[k]: raise ValueError("Unexpected stage")
        d=day(s["observed_on"])
        if d>as_of: raise ValueError("Future stage")
        stages[k][kind]=(word(s["generation"]),d,word(s["reviewer"]))
    result={}
    kinds=("introduced","switched","retired","attested")
    for k,(p,old,new) in rotations.items():
        records=stages[k]
        issues=[]
        expected=dict(zip(kinds,(new,new,old,old)))
        for kind in kinds:
            if kind not in records: issues.append(kind+"_missing")
            elif records[kind][0]!=expected[kind]: issues.append(kind+"_wrong_generation")
        timeline=[records[t][1] for t in kinds if t in records]
        if timeline!=sorted(timeline): issues.append("stage_order")
        overlap=None
        if "switched" in records and "retired" in records:
            overlap=(records["retired"][1]-records["switched"][1]).days
            lo,hi=policies[p]
            if overlap<lo: issues.append("overlap_too_short")
            if overlap>hi: issues.append("retirement_overdue")
        if "retired" in records and "attested" in records and records["retired"][2]==records["attested"][2]: issues.append("same_retirement_reviewer")
        result[k]={"state":"review" if issues else "ready","issues":issues,"overlap_days":overlap,"profile":p}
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
