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
    fields(data,"schema baseline current max_downgrade_percent")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    limit=data["max_downgrade_percent"]
    if type(limit) is not int or not 0<=limit<=100: raise ValueError("Invalid limit")
    ranks={"open":0,"partial":1,"closed":2}
    def parse(rows):
        out={}
        for r in collection(rows):
            fields(r,"control group status")
            k=word(r["control"]); group=word(r["group"]); status=word(r["status"])
            if k in out or status not in ranks: raise ValueError("Invalid snapshot row")
            out[k]=(group,status)
        return out
    before,after=parse(data["baseline"]),parse(data["current"])
    result=defaultdict(lambda:{"new":[],"retired":[],"moved":[],"downgraded":[],"paired":0,"transitions":{}})
    for k in sorted(before.keys()|after.keys()):
        a,b=before.get(k),after.get(k)
        if not a: result[b[0]]["new"].append(k); continue
        if not b: result[a[0]]["retired"].append(k); continue
        if a[0]!=b[0]:
            result[a[0]]["moved"].append(k); result[b[0]]["moved"].append(k); continue
        x=result[b[0]]; x["paired"]+=1
        t=a[1]+"-"+b[1]; x["transitions"][t]=x["transitions"].get(t,0)+1
        if ranks[b[1]]<ranks[a[1]]: x["downgraded"].append(k)
    for x in result.values():
        x["state"]="review" if 100*len(x["downgraded"])>limit*x["paired"] else "ready"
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
