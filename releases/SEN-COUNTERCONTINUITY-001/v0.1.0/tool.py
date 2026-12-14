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
    fields(data,"baseline candidate required")
    pat=r"[A-Za-z_][A-Za-z0-9_]{0,127}"
    names=[word(n,pat) for n in collection(data["required"])]
    if len(set(names))!=len(names): raise ValueError("Duplicate required counter")
    def parse(s):
        if not isinstance(s,str) or len(s)>1024*1024: raise ValueError("Expected bounded counter snapshot")
        declared=set(); out={}
        for line in map(str.strip,s.splitlines()):
            if not line or line.startswith("# HELP "): continue
            if line.startswith("# TYPE "):
                parts=line.split()
                if len(parts)!=4 or parts[3]!="counter": raise ValueError("Only counter types supported")
                k=word(parts[2],pat)
                if k in declared or k in out: raise ValueError("Unexpected type declaration")
                declared.add(k); continue
            if line.startswith("#"): raise ValueError("Unsupported directive")
            p=line.split()
            if len(p)!=2: raise ValueError("Expected one unlabeled number")
            k=word(p[0],pat)
            v=int(word(p[1],r"[0-9]{1,20}"))
            if k not in declared or k in out: raise ValueError("Missing type or duplicate sample")
            out[k]=v
            if len(out)>10000: raise ValueError("Sample limit")
        if declared!=out.keys(): raise ValueError("Missing sample for declared counter")
        return out
    a,b=parse(data["baseline"]),parse(data["candidate"])
    out={}
    for k in sorted(names):
        issues=[]
        if k not in a: issues.append("baseline_missing")
        if k not in b: issues.append("candidate_missing")
        delta=b[k]-a[k] if not issues else None
        if delta is not None and delta<0: issues.append("counter_decreased")
        out[k]={"state":"review" if issues else "ready","issues":issues,"delta":delta}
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
