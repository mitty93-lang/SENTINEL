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
    fields(data,"schema as_of max_age_days required observations")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    now=day(data["as_of"]); limit=data["max_age_days"]
    if type(limit) is not int or not 0<=limit<=365: raise ValueError("Invalid freshness policy")
    names=set()
    for value in collection(data["required"]):
        k=word(value)
        if k in names: raise ValueError("Duplicate required system")
        names.add(k)
    by=defaultdict(dict); rows=data["observations"]
    if not isinstance(rows,list) or len(rows)>20000: raise ValueError("Invalid observation list")
    for r in rows:
        fields(r,"system date output error"); k=word(r["system"]); at=day(r["date"])
        status,err=r["output"],r["error"]
        if k not in names or at>now or at in by[k]: raise ValueError("Unknown system, future or duplicate date")
        if (status is None)==(err is None): raise ValueError("Expected output or error")
        if status is not None:
            if status not in ("True","False"): raise ValueError("Invalid boolean receipt")
            state="enabled" if status=="True" else "disabled"
        else:
            if not isinstance(err,str) or not 1<=len(err)<=256: raise ValueError("Invalid error summary")
            state={"Access was denied.":"access_denied",
                   "Cmdlet not supported on this platform.":"not_supported"}.get(err,"unrecognized_error")
        by[k][at]=state
    out={}
    for k in sorted(names):
        if not by[k]:
            out[k]={"state":"review","classification":"receipt_missing","stale":None}
            continue
        at=max(by[k]); state=by[k][at]; stale=(now-at).days>limit
        out[k]={"state":"ready" if state=="enabled" and not stale else "review",
                "classification":state,"stale":stale}
    return out

def main():
    parser=argparse.ArgumentParser(description="BootQueryReceipt: offline evidence review.")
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
