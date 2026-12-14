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
    fields(data,"schema snapshot pools population reviews")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError()
    at=day(data["snapshot"]); pools={}; items={}; views=defaultdict(list); seen=set()
    for x in collection(data["pools"]):
        fields(x,"id required owner"); k=word(x["id"]); n=x["required"]
        if k in pools or type(n) is not int or not 1<=n<=20000: raise ValueError()
        pools[k]=n,word(x["owner"])
    for x in collection(data["population"]):
        fields(x,"id pool digest"); i=word(x["id"]); p=word(x["pool"])
        if i in items or p not in pools: raise ValueError()
        items[i]=p,word(x["digest"],r"[0-9a-f]{64}")
    if not isinstance(data["reviews"],list) or len(data["reviews"])>20000: raise ValueError()
    ignored=Counter()
    for x in data["reviews"]:
        fields(x,"id item reviewer digest on result"); i=word(x["id"]); item=word(x["item"]); who=word(x["reviewer"]); when=day(x["on"])
        if i in seen or item not in items or x["result"] not in ("accepted","rejected","inconclusive"): raise ValueError()
        seen.add(i); digest=word(x["digest"],r"[0-9a-f]{64}"); pool=items[item][0]
        if when>at or who==pools[pool][1]: ignored[pool]+=1
        else: views[item].append((when,i,digest,x["result"]))
    grouped=defaultdict(dict)
    for i,(pool,want) in sorted(items.items()):
        rows=views[i]; recent=max((r[0] for r in rows),default=None)
        latest=[r for r in rows if r[0]==recent]
        status="accepted"
        if not latest: status="no-independent-review"
        elif any(x[2]!=want for x in latest): status="digest-mismatch"
        elif len({x[3] for x in latest})>1: status="conflicting-review"
        else: status=latest[0][3]
        grouped[pool][i]=dict(status=status,receipt_ids=sorted(x[1] for x in latest))
    out={}
    for k,(required,_) in sorted(pools.items()):
        members=grouped[k]; accepted=sum(m["status"]=="accepted" for m in members.values()); gap=max(0,required-accepted)
        adverse=sorted(i for i,m in members.items() if m["status"] in ("rejected","conflicting-review","digest-mismatch"))
        out[k]=dict(state="review" if gap or adverse else "ready",required=required,accepted=accepted,
                    sample_shortfall=gap,adverse_items=adverse,ignored_reviews=ignored[k],items=members)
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
