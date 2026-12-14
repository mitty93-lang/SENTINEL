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
    fields(data,"schema as_of months series observations")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    today=day(data["as_of"])
    def month(v):
        return day(word(v,r"[0-9]{4}-[0-9]{2}")+"-01")
    months={}
    for m in collection(data["months"]):
        fields(m,"month due")
        k=word(m["month"])
        t=month(k); due=day(m["due"])
        if k in months or due<t: raise ValueError("Invalid month deadline")
        months[k]=due
    series={}
    for s in collection(data["series"]):
        fields(s,"series required_metrics")
        k=word(s["series"])
        req=[word(e) for e in collection(s["required_metrics"])]
        if k in series or len(set(req))!=len(req): raise ValueError("Duplicate metric or series")
        series[k]=set(req)
    if len(months)*sum(map(len,series.values()))>200000: raise ValueError("Metric matrix too large")
    reports={}
    for r in collection(data["observations"]):
        fields(r,"series month metric status count published_on")
        s,k,v=(word(r[e]) for e in ("series","month","metric"))
        key=(s,k,v)
        if s not in series or k not in months or v not in series[s] or key in reports or r["status"] not in ("reported","suppressed","not-collected"): raise ValueError("Invalid observation")
        d=day(r["published_on"]); n=r["count"]
        if not month(k)<=d<=today: raise ValueError("Invalid publication date")
        if r["status"]=="reported":
            if type(n) is not int or not 0<=n<=1000000000: raise ValueError("Invalid reported count")
        elif n is not None: raise ValueError("Withheld or uncollected values must be null")
        reports[key]=(r["status"],n,d)
    result={}
    for s,req in sorted(series.items()):
        details={}
        for k,due in sorted(months.items()):
            outcomes={}
            for metric in sorted(req):
                a=reports.get((s,k,metric))
                if a is None: outcomes[metric]={"status":"overdue" if today>due else "pending"}
                else: outcomes[metric]={"status":a[0],"count":a[1],"late":a[2]>due}
            details[k]=outcomes
        needs=any(v["status"]=="overdue" or v.get("late",False) for row in details.values() for v in row.values())
        result[s]={"state":"review" if needs else "ready","months":details,"pending_count":sum(v["status"]=="pending" for row in details.values() for v in row.values())}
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
