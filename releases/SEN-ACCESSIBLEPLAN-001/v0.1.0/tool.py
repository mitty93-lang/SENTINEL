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
    fields(data,"schema as_of budgets options")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError()
    day(data["as_of"]); budgets={}; out={}
    def number(x,lo,hi):
        if type(x) is not int or not lo<=x<=hi: raise ValueError()
        return x
    def labels(value):
        if not isinstance(value,list) or len(value)>512: raise ValueError()
        result={word(v) for v in value}
        if len(result)!=len(value): raise ValueError()
        return result
    for x in collection(data["budgets"]):
        fields(x,"id funds_cents staff_hours"); k=word(x["id"])
        if k in budgets: raise ValueError()
        budgets[k]=number(x["funds_cents"],0,10**12),number(x["staff_hours"],0,10**7)
    for x in collection(data["options"]):
        fields(x,"id budget setup_cents annual_cents hours years essential coverage")
        k=word(x["id"]); budget=word(x["budget"])
        if k in out or budget not in budgets: raise ValueError()
        cap,team=budgets[budget]; cost=number(x["setup_cents"],0,10**12)+number(x["annual_cents"],0,10**12)*number(x["years"],1,25)
        hours=number(x["hours"],0,10**7); need=labels(x["essential"]); have=labels(x["coverage"]); issues=[]
        if not need: raise ValueError()
        if cost>cap: issues.append("over-lifecycle-budget")
        if hours>team: issues.append("over-staff-hours")
        if need-have: issues.append("missing-essential-deliverables")
        out[k]=dict(state="review" if issues else "ready",issues=issues,lifecycle_cents=cost,
                    funds_remaining_cents=cap-cost,staff_hours_remaining=team-hours,missing_essentials=sorted(need-have))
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
