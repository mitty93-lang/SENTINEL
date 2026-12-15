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
    fields(data,"preferences expected")
    p=data["preferences"]
    fields(p,"AttackSurfaceReductionRules_Ids AttackSurfaceReductionRules_Actions")
    ids,actions=p["AttackSurfaceReductionRules_Ids"],p["AttackSurfaceReductionRules_Actions"]
    if not isinstance(ids,list) or not isinstance(actions,list) or len(ids)!=len(actions) or len(ids)>10000: raise ValueError("Mismatched preference arrays")
    modes={0:"disabled",1:"block",2:"audit",6:"warn"}
    def guid(x): return word(x,r"[0-9A-Fa-f]{8}-(?:[0-9A-Fa-f]{4}-){3}[0-9A-Fa-f]{12}").lower()
    found={}
    for k,v in zip(ids,actions):
        k=guid(k)
        if k in found or type(v) is not int or v not in modes: raise ValueError("Unsupported or duplicate observed rule")
        found[k]=modes[v]
    tracked=set(); alias=set(); out={}
    for row in collection(data["expected"]):
        fields(row,"label id mode")
        k=guid(row["id"]); label=word(row["label"]); required=row["mode"]
        if k in tracked or label in alias or label=="summary" or required not in modes.values(): raise ValueError("Invalid expected rule")
        tracked.add(k); alias.add(label)
        got=found.get(k); reasons=[]
        if got is None: reasons.append("preference_missing")
        elif got!=required: reasons.append("action_mismatch")
        out[label]={"state":"review" if reasons else "ready","issues":reasons,"observed":got,"required":required}
    out["summary"]={"state":"ready","untracked_rules":len(found.keys()-tracked)}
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
