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
    fields(data,"schema required evidence")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError()
    req={}; seen=set(); evidence=defaultdict(list)
    for x in collection(data["required"]):
        fields(x,"id owner sources"); k=word(x["id"]); s=x["sources"]
        if k in req or not isinstance(s,list) or not 1<=len(s)<=64 or len({word(v) for v in s})!=len(s): raise ValueError()
        req[k]=word(x["owner"]),set(s)
    if not isinstance(data["evidence"],list) or len(data["evidence"])>20000: raise ValueError()
    for x in data["evidence"]:
        fields(x,"id control source state"); i=word(x["id"]); k=word(x["control"]); s=word(x["source"])
        if i in seen or k not in req or s not in req[k][1] or x["state"] not in ("pass","fail","not-tested"): raise ValueError()
        seen.add(i); evidence[k,s].append((i,x["state"]))
    out={}
    for k,(owner,sources) in sorted(req.items()):
        results={}
        for s in sorted(sources):
            tests=evidence[k,s]; flags={x[1] for x in tests if x[1]!="not-tested"}
            state="contradictory" if len(flags)==2 else "failed" if "fail" in flags else "passed" if "pass" in flags else "not-tested" if tests else "missing"
            results[s]=dict(status=state,receipts=sorted(x[0] for x in tests))
        failures=[s for s,x in results.items() if x["status"]!="passed"]
        out[k]=dict(state="review" if failures else "ready",owner=owner,evidence=results,needs_attention=failures)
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
