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

def review(data):
    fields(data,"schema starts ends duties shifts")
    if type(data["schema"]) is not int or data["schema"]!=1:
        raise ValueError("Expected schema 1")
    start,end=day(data["starts"]),day(data["ends"])
    if not 0<=(end-start).days<=366:
        raise ValueError("Invalid exercise dates")
    duties=data["duties"]; shifts=data["shifts"]
    if not isinstance(duties,list) or not 1<=len(duties)<=100 or not isinstance(shifts,list) or len(shifts)>20000:
        raise ValueError("Invalid assignment count")
    required={word(v) for v in duties}
    if len(required)!=len(duties):
        raise ValueError("Duplicate duty")
    coverage={k:set() for k in required}
    for x in shifts:
        fields(x,"duty team on")
        duty,team,when=word(x["duty"]),word(x["team"]),day(x["on"])
        if duty not in coverage or not start<=when<=end:
            raise ValueError("Unknown duty or shift outside exercise")
        cell=(when,team)
        if cell in coverage[duty]:
            raise ValueError("Duplicate assignment")
        coverage[duty].add(cell)
    out=[]
    for duty,assign in sorted(coverage.items()):
        by=Counter(when for when,_ in assign)
        missing=[i for i in range((end-start).days+1) if start.fromordinal(start.toordinal()+i) not in by]
        overlap=sorted(d.isoformat() for d,n in by.items() if n>1)
        out.append(dict(duty=duty,missing_days=[start.fromordinal(start.toordinal()+i).isoformat() for i in missing],overlap_days=overlap))
    return {"rows":out,"needs_review":sum(bool(x["missing_days"] or x["overlap_days"]) for x in out)}
def main():
    p=argparse.ArgumentParser()
    p.add_argument("record",type=Path)
    a=p.parse_args()
    print(CREDIT,file=sys.stderr)
    try:
        data,digest=read(a.record)
        r=review(data)
    except (ValueError,OSError,RecursionError):
        print("Invalid record.",file=sys.stderr)
        return 2
    r["input_sha256"]=digest
    print(json.dumps(r,sort_keys=True))
    return int(bool(r["needs_review"]))
if __name__=="__main__":
    sys.exit(main())
