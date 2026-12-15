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
    fields(data,"schema streams")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    def number(v,lo,hi):
        if type(v) is not int or not lo<=v<=hi: raise ValueError("Invalid integer field")
        return v
    out={}
    for r in collection(data["streams"]):
        fields(r,"id ceiling_ms required_basis_points min_observations buckets")
        k=word(r["id"])
        if k in out: raise ValueError("Duplicate stream")
        ceiling=number(r["ceiling_ms"],0,10**9)
        required=number(r["required_basis_points"],1,10000)
        minimum=number(r["min_observations"],1,10**12)
        buckets=collection(r["buckets"])
        if not 2<=len(buckets)<=1024: raise ValueError("Invalid bucket count")
        last_bound=-1; last_count=0; lower=0; upper=None; total=None
        for i,b in enumerate(buckets):
            fields(b,"le_ms cumulative")
            bound=b["le_ms"]; count=number(b["cumulative"],last_count,10**12)
            last_count=count
            if i==len(buckets)-1:
                if bound is not None: raise ValueError("Missing unbounded bucket")
                total=count
            else:
                bound=number(bound,last_bound+1,10**9); last_bound=bound
                if bound<=ceiling: lower=count
                if upper is None and bound>=ceiling: upper=count
        if upper is None: upper=total
        if total<minimum: verdict="insufficient_observations"
        elif lower*10000>=required*total: verdict="meets_target"
        elif upper*10000<required*total: verdict="misses_target"
        else: verdict="resolution_insufficient"
        out[k]={"state":"ready" if verdict=="meets_target" else "review",
                "verdict":verdict,"total":total,"within_ceiling_lower":lower,
                "within_ceiling_upper":upper,"ceiling_ms":ceiling,
                "required_basis_points":required}
    return out

def main():
    parser=argparse.ArgumentParser(description="Review latency evidence against a declared service objective without histogram interpolation.")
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
