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
    fields(data,"schema as_of baseline candidate changes")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    as_of=day(data["as_of"])
    def matrix(src):
        out={}
        for r in collection(src):
            fields(r,"role owner functions")
            k=word(r["role"])
            items=[word(v) for v in collection(r["functions"])]
            if k in out or len(items)!=len(set(items)): raise ValueError("Duplicate role or function")
            out[k]=(word(r["owner"]),set(items))
        return out
    before=matrix(data["baseline"])
    after=matrix(data["candidate"])
    records=data["changes"]
    if not isinstance(records,list) or len(records)>20000: raise ValueError("Invalid change receipt list")
    approved={}
    for c in records:
        fields(c,"role function direction reviewer signed_on expires_on status")
        role,function=word(c["role"]),word(c["function"])
        who=word(c["reviewer"])
        key=(role,function,c["direction"])
        start,end=day(c["signed_on"]),day(c["expires_on"])
        if role not in set(before)|set(after) or not isinstance(c["direction"],str) or c["direction"] not in ("added","removed") or key in approved or end<start or start>as_of or c["status"] not in ("approved","held"): raise ValueError("Invalid change receipt")
        approved[key]=(who,end,c["status"])
    result={}
    matched=set()
    for role in sorted(set(before)|set(after)):
        old,oldf=before.get(role,(None,set()))
        new,newf=after.get(role,(None,set()))
        groups={"added":sorted(newf-oldf),"removed":sorted(oldf-newf)}
        issues=[]
        for direct, funcs in groups.items():
            for f in funcs:
                key=(role,f,direct); receipt=approved.get(key)
                if not receipt:
                    issues.append([direct,f,"missing_receipt"])
                    continue
                matched.add(key)
                who,end,status=receipt
                if status=="held": issues.append([direct,f,"decision_held"])
                if end<as_of: issues.append([direct,f,"receipt_expired"])
                if who in (old,new): issues.append([direct,f,"reviewer_owns_role"])
        if old is not None and new is not None and old!=new: issues.append(["owner","change","review_owner_transfer"])
        result[role]={"state":"review" if issues else "ready","changes":groups,"issues":issues}
    if set(approved)!=matched: raise ValueError("Receipt does not match a declared change")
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
