# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Summarize saved aggregate DNS response evidence."""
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

from fractions import Fraction
OUTCOMES=("success","name_error","server_error","refused","timeout")

def integer(v,lo,hi):
    if type(v) is not int or not lo<=v<=hi:
        raise ValueError("Invalid count or threshold")
    return v

def audit(packet):
    fields(packet,"schema from_date through_date policy rows")
    if type(packet["schema"]) is not int or packet["schema"]!=1:
        raise ValueError("Expected schema 1")
    start,end=day(packet["from_date"]),day(packet["through_date"])
    if not 0<=(end-start).days<=365:
        raise ValueError("Invalid inclusive review period")
    p=packet["policy"]
    fields(p,"min_observations max_failure_bps max_name_error_bps")
    minimum=integer(p["min_observations"],1,1000000000)
    maxfail=integer(p["max_failure_bps"],0,10000)
    maxname=integer(p["max_name_error_bps"],0,10000)
    rows=packet["rows"]
    if not isinstance(rows,list) or not 1<=len(rows)<=20000:
        raise ValueError("Expected 1–20000 aggregate rows")
    seen=set(); by=defaultdict(Counter); periods=Counter()
    ignored=0
    for row in rows:
        fields(row,"day cohort "+" ".join(OUTCOMES))
        d,c=day(row["day"]),word(row["cohort"])
        k=c,d
        if k in seen:
            raise ValueError("Duplicate cohort-day")
        seen.add(k)
        v={x:integer(row[x],0,1000000000) for x in OUTCOMES}
        if not start<=d<=end:
            ignored+=1
            continue
        by[c].update(v); periods[c]+=1
    if not by:
        raise ValueError("No rows inside review period")
    output=[]
    for cohort,values in sorted(by.items()):
        count=sum(values.values())
        failure=sum(values[v] for v in ("server_error","refused","timeout"))
        nx=values["name_error"]
        reasons=[]
        if count<minimum:
            reasons=["insufficient-volume"]
        else:
            if failure*10000>maxfail*count:
                reasons.append("failure-budget")
            if nx*10000>maxname*count:
                reasons.append("name-error-budget")
        def rate(n):
            return str(Fraction(10000*n,count)) if count else None
        output.append(dict(cohort=cohort,days_reported=periods[cohort],observations=count,
                           outcomes=dict(values),failure_bps=rate(failure),name_error_bps=rate(nx),
                           state="insufficient" if count<minimum else "review" if reasons else "within-policy",
                           reasons=reasons))
    return {"groups":output,"excluded_rows":ignored,"period_days":(end-start).days+1}

def main():
    p=argparse.ArgumentParser(description=__doc__,epilog=CREDIT)
    p.add_argument("evidence",type=Path)
    args=p.parse_args()
    print(CREDIT,file=sys.stderr)
    try:
        packet,digest=read(args.evidence)
        result=audit(packet)
    except (ValueError,OSError,RecursionError) as exc:
        print(f"Invalid evidence: {exc}",file=sys.stderr)
        return 2
    result["input_sha256"]=digest
    print(json.dumps(result,sort_keys=True,indent=2))
    return int(any(r["state"]!="within-policy" for r in result["groups"]))

if __name__=="__main__":
    sys.exit(main())
