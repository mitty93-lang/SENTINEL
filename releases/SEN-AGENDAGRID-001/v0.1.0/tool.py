# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Validate the coverage of discussion-only resilience tabletop agendas."""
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

def section(values,limit,label):
    if not isinstance(values,list) or not 1<=len(values)<=limit:
        raise ValueError(f"Expected 1–{limit} {label}")
    return values

def labels(values,limit,label):
    rows=section(values,limit,label); result={word(v) for v in rows}
    if len(rows)!=len(result):
        raise ValueError(f"Duplicate {label}")
    return result

def audit(data):
    fields(data,"schema required sessions")
    if type(data["schema"]) is not int or data["schema"]!=1:
        raise ValueError("Expected schema 1")
    req={}
    for x in section(data["required"],2000,"requirements"):
        fields(x,"objective roles min_sessions")
        o=word(x["objective"]); roles=labels(x["roles"],128,"required roles"); n=x["min_sessions"]
        if o in req or type(n) is not int or not 1<=n<=50:
            raise ValueError("Duplicate objective or invalid minimum")
        req[o]=(roles,n)
    sessions=set(); minutes=0; maprows=defaultdict(list)
    for x in section(data["sessions"],10000,"sessions"):
        fields(x,"id minutes roles objectives")
        uid=word(x["id"]); mins=x["minutes"]
        if uid in sessions or type(mins) is not int or not 1<=mins<=480:
            raise ValueError("Duplicate session or invalid duration")
        sessions.add(uid); minutes+=mins
        roles=labels(x["roles"],128,"session roles")
        covered=labels(x["objectives"],128,"session objectives")
        if not covered<=req.keys():
            raise ValueError("Session references unknown objective")
        for objective in covered:
            absent=req[objective][0]-roles
            maprows[objective].append((uid,sorted(absent)))
    output=[]
    for objective,(required,minimum) in sorted(req.items()):
        qualified=[]; partial=[]
        for uid,missing in sorted(maprows[objective]):
            if missing:
                partial.append(dict(session=uid,missing_roles=missing))
            else:
                qualified.append(uid)
        status=("covered" if len(qualified)>=minimum else "partial" if maprows[objective] else "missing")
        output.append(dict(objective=objective,required_roles=sorted(required),minimum_sessions=minimum,
                           qualified_sessions=qualified,partial_sessions=partial,status=status))
    counts=Counter(x["status"] for x in output)
    return {"agenda_minutes":minutes,"session_count":len(sessions),"counts":dict(counts),"objectives":output}

def main():
    p=argparse.ArgumentParser(description=__doc__,epilog=CREDIT); p.add_argument("agenda",type=Path); a=p.parse_args()
    print(CREDIT,file=sys.stderr)
    try:
        data,digest=read(a.agenda); result=audit(data)
    except (ValueError,OSError,RecursionError) as exc:
        print(f"Invalid agenda: {exc}",file=sys.stderr)
        return 2
    result["input_sha256"]=digest
    print(json.dumps(result,sort_keys=True,indent=2))
    return int(any(x["status"]!="covered" for x in result["objectives"]))

if __name__=="__main__":
    sys.exit(main())
