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
    fields(data,"schema minimum_count series comparisons")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError()
    n=data["minimum_count"]; entries={}; out={}
    if type(n) is not int or not 1<=n<=100000000: raise ValueError()
    for x in collection(data["series"]):
        fields(x,"id unit start end definitions count citation"); k=word(x["id"]); a=day(x["start"]); b=day(x["end"]); v=x["count"]
        if k in entries or a>b or type(v) is not int or not 0<=v<=10**12: raise ValueError()
        entries[k]=dict(unit=word(x["unit"]),definition=word(x["definitions"]),start=a,end=b,count=v,citation=word(x["citation"]))
    for x in collection(data["comparisons"]):
        fields(x,"id baseline later"); i=word(x["id"]); a=word(x["baseline"]); b=word(x["later"])
        if i in out or a not in entries or b not in entries or a==b: raise ValueError()
        l,r=entries[a],entries[b]; blockers=[]
        if l["end"]>=r["start"]: blockers.append("periods-not-in-order")
        if l["unit"]!=r["unit"]: blockers.append("unit-mismatch")
        if l["definition"]!=r["definition"]: blockers.append("definition-mismatch")
        if min(l["count"],r["count"])<n: blockers.append("below-publication-floor")
        out[i]=dict(state="review" if blockers else "ready",issues=blockers,delta=None if blockers else r["count"]-l["count"],
                    source_labels=[l["citation"],r["citation"]])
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
