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
    import csv,io,uuid
    fields(data,"csv expected")
    s=data["csv"]
    if not isinstance(s,str) or len(s)>1024*1024: raise ValueError("Expected bounded audit policy CSV")
    def guid(v):
        if not isinstance(v,str) or not re.fullmatch(r"(?:[0-9a-fA-F-]{36}|\{[0-9a-fA-F-]{36}\})",v): raise ValueError("Expected subcategory GUID")
        return str(uuid.UUID(v.strip("{}")))
    header="Machine Name,Policy Target,Subcategory,Subcategory GUID,Inclusion Setting,Exclusion Setting,Setting Value".split(",")
    found={}; skipped=0
    try:
        rows=csv.DictReader(io.StringIO(s.lstrip("\ufeff")),strict=True)
        if rows.fieldnames!=header: raise ValueError("Expected exact English audit policy header")
        for index,r in enumerate(rows):
            if index>=20000 or None in r or any(v is None for v in r.values()): raise ValueError("Malformed or oversized CSV")
            if r["Policy Target"]!="System": skipped+=1; continue
            k=guid(r["Subcategory GUID"]); v=r["Setting Value"]
            if k in found or v not in ("0","1","2","3"): raise ValueError("Duplicate or unsupported system value")
            found[k]=int(v)
    except csv.Error as e: raise ValueError("Malformed policy CSV") from e
    out={}; seen=set()
    for p in collection(data["expected"]):
        fields(p,"label guid value")
        label=word(p["label"]); k=guid(p["guid"]); v=p["value"]
        if label in out or label=="summary" or k in seen or type(v) is not int or not 0<=v<=3: raise ValueError("Invalid expected setting")
        seen.add(k); got=found.get(k)
        issues=["system_subcategory_missing"] if got is None else ["setting_value_mismatch"] if got!=v else []
        out[label]={"state":"review" if issues else "ready","issues":issues,"observed":got,"expected":v}
    out["summary"]={"state":"ready","ignored_non_system_rows":skipped,"untracked_system_rows":len(found.keys()-seen)}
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
