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
    fields(data,"original projected policy")
    p=data["policy"]; fields(p,"identity retained_fields")
    key=word(p["identity"],r"[A-Za-z_][A-Za-z0-9_]{0,63}")
    names=[word(v,r"[A-Za-z_][A-Za-z0-9_]{0,63}") for v in collection(p["retained_fields"])]
    if key in names or len(names)!=len(set(names)) or len(names)>100: raise ValueError("Invalid projection policy")
    allowed={key,*names}
    def rows(items):
        out={}
        for r in collection(items):
            if not isinstance(r,dict) or len(r)>200 or any(type(x) not in (str,int,bool,type(None)) for x in r.values()): raise ValueError("Expected flat scalar record")
            ident=word(r.get(key),r"[A-Za-z0-9_-]{1,128}")
            if ident in out: raise ValueError("Duplicate record identity")
            out[ident]=r
        return out
    before,after=rows(data["original"]),rows(data["projected"])
    missing=len(before.keys()-after.keys()); extra=len(after.keys()-before.keys())
    original_missing=sum(not allowed<=x.keys() for x in before.values())
    residual=sum(bool(x.keys()-allowed) for x in after.values())
    omitted=sum(not allowed<=x.keys() for x in after.values())
    altered=0
    for k in before.keys()&after.keys():
        a,b=before[k],after[k]
        altered+=any(n in a and n in b and (type(a[n]) is not type(b[n]) or a[n]!=b[n]) for n in names)
    totals={"missing_rows":missing,"extra_rows":extra,"incomplete_original_rows":original_missing,"rows_with_extra_fields":residual,"rows_with_missing_fields":omitted,"rows_with_changed_values":altered}
    return {"projection":{"state":"review" if any(totals.values()) else "ready",**totals}}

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
