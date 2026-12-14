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
    fields(data,"users groups")
    def page(v):
        if not isinstance(v,dict) or "urn:ietf:params:scim:api:messages:2.0:ListResponse" not in v.get("schemas",[]): raise ValueError("Expected SCIM ListResponse")
        out=v.get("Resources",[]); n=v.get("totalResults")
        if not isinstance(out,list) or len(out)>20000 or type(n) is not int or n!=len(out) or v.get("startIndex",1)!=1: raise ValueError("Incomplete list page")
        if any(not isinstance(x,dict) for x in out): raise ValueError("Invalid list row")
        return out
    def opaque(v): return word(v,r"[A-Za-z0-9_-]{1,128}")
    users={}
    for u in page(data["users"]):
        k=opaque(u.get("id"))
        if k in users or type(u.get("active")) is not bool: raise ValueError("User needs unique id and explicit active boolean")
        users[k]=u["active"]
    result={}; count=0
    for g in page(data["groups"]):
        k=opaque(g.get("id")); members=g.get("members",[])
        if k in result or not isinstance(members,list): raise ValueError("Invalid group")
        count+=len(members)
        if count>200000: raise ValueError("Member limit")
        known=set(); inactive=missing=0
        for m in members:
            if not isinstance(m,dict) or m.get("type","User")!="User": raise ValueError("Expected user-only direct membership")
            v=opaque(m.get("value"))
            if v in known: raise ValueError("Duplicate membership")
            known.add(v)
            if v not in users: missing+=1
            elif not users[v]: inactive+=1
        result[k]={"state":"review" if inactive or missing else "ready","direct_members":len(known),"inactive_members":inactive,"unmatched_members":missing}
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
