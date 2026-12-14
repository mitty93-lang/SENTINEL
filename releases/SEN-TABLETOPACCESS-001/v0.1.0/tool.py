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
    fields(data,"schema cohorts sessions")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError()
    cohorts={}; assigned=defaultdict(set); seen=set(); parsed=[]
    def tags(rows):
        if not isinstance(rows,list) or len(rows)>128: raise ValueError()
        items={word(x) for x in rows}
        if len(items)!=len(rows): raise ValueError()
        return items
    def seats(n):
        if type(n) is not int or not 1<=n<=100000: raise ValueError()
        return n
    for x in collection(data["cohorts"]):
        fields(x,"id minimum_capacity formats required_roles"); k=word(x["id"])
        if k in cohorts: raise ValueError()
        cohorts[k]=seats(x["minimum_capacity"]),tags(x["formats"]),tags(x["required_roles"])
    if not isinstance(data["sessions"],list) or len(data["sessions"])>20000: raise ValueError()
    for x in data["sessions"]:
        fields(x,"id cohort day capacity formats assignments"); i=word(x["id"]); k=word(x["cohort"]); dt=day(x["day"]); capacity=seats(x["capacity"]); formats=tags(x["formats"])
        if i in seen or k not in cohorts or not isinstance(x["assignments"],list) or len(x["assignments"])>128: raise ValueError()
        seen.add(i); roles={}
        for q in x["assignments"]:
            fields(q,"role team"); role=word(q["role"]); team=word(q["team"])
            if role in roles: raise ValueError()
            roles[role]=team; assigned[dt,team].add(i)
        parsed.append((i,k,dt,capacity,formats,roles))
    details=defaultdict(dict)
    for i,k,dt,cap,formats,roles in sorted(parsed):
        minimum,want_formats,want_roles=cohorts[k]
        absent=sorted(want_formats-formats); vacant=sorted(want_roles-roles.keys())
        collision=sorted(q for q in set(roles.values()) if len(assigned[dt,q])>1)
        details[k][i]=dict(eligible=not (cap<minimum or absent or vacant or collision),
                           capacity_shortfall=max(0,minimum-cap),missing_formats=absent,unassigned_roles=vacant,shared_teams=collision)
    return {k:dict(state="ready" if any(v["eligible"] for v in details[k].values()) else "review",
                   eligible_sessions=[i for i,v in details[k].items() if v["eligible"]],sessions=details[k]) for k in sorted(cohorts)}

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
