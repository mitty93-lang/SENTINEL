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
    fields(data,"schema as_of roles roster bindings reviews")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError()
    at=day(data["as_of"]); roles={}; roster={}; bindings={}; reviews=defaultdict(list); same=Counter(); seen=set()
    for x in collection(data["roles"]):
        fields(x,"id owner max_review_age"); k=word(x["id"]); age=x["max_review_age"]
        if k in roles or type(age) is not int or not 0<=age<=3660: raise ValueError()
        roles[k]=word(x["owner"]),age
    for x in collection(data["roster"]):
        fields(x,"id state"); k=word(x["id"])
        if k in roster or x["state"] not in ("active","inactive","departed"): raise ValueError()
        roster[k]=x["state"]
    membership=set()
    for x in collection(data["bindings"]):
        fields(x,"id role member entitled_through"); k=word(x["id"]); role=word(x["role"]); member=word(x["member"])
        if k in bindings or role not in roles or (role,member) in membership: raise ValueError()
        membership.add((role,member)); bindings[k]=role,member,day(x["entitled_through"])
    if not isinstance(data["reviews"],list) or len(data["reviews"])>20000: raise ValueError()
    for x in data["reviews"]:
        fields(x,"id binding reviewer date decision"); i=word(x["id"]); k=word(x["binding"]); who=word(x["reviewer"]); dt=day(x["date"])
        if i in seen or k not in bindings or x["decision"] not in ("retain","revoke"): raise ValueError()
        seen.add(i)
        if dt<=at:
            if who==roles[bindings[k][0]][0]: same[k]+=1
            else: reviews[k].append((dt,i,x["decision"]))
    out={}
    for k,(role,member,until) in sorted(bindings.items()):
        owner,age=roles[role]; issues=[]
        if member not in roster: issues.append("not-on-roster")
        elif roster[member]!="active": issues.append("member-not-active")
        if until<at: issues.append("entitlement-ended")
        dt=max((r[0] for r in reviews[k]),default=None); candidates=[r for r in reviews[k] if r[0]==dt]
        if dt is None: issues.append("missing-independent-review")
        elif (at-dt).days>age: issues.append("stale-review")
        elif len({r[2] for r in candidates})>1: issues.append("conflicting-review")
        elif candidates[0][2]=="revoke": issues.append("revoke-recommended")
        out[k]=dict(state="review" if issues else "ready",role=role,owner=owner,issues=issues,
                    latest_receipts=sorted(r[1] for r in candidates),owner_only_receipt_count=same[k])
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
