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
    fields(data,"schema groups")
    if type(data["schema"]) is not int or data["schema"] != 1:
        raise ValueError("Unsupported schema")
    out={}
    for g in collection(data["groups"]):
        fields(g,"group members")
        key=word(g["group"])
        if key in out: raise ValueError("Duplicate group")
        members=collection(g["members"])
        if len(members)>128: raise ValueError("Group exceeds 128 voting members")
        seen=set(); healthy_by_zone=Counter()
        for m in members:
            fields(m,"id zone healthy")
            identity=word(m["id"]); zone=word(m["zone"])
            if identity in seen or type(m["healthy"]) is not bool:
                raise ValueError("Invalid or duplicate voting member")
            seen.add(identity)
            healthy_by_zone[zone]+=int(m["healthy"])
        healthy=sum(healthy_by_zone.values())
        majority=len(members)//2+1
        surviving={zone:healthy-count for zone,count in sorted(healthy_by_zone.items())}
        issues=[]
        if healthy<majority: issues.append("baseline_below_majority")
        if min(surviving.values())<majority: issues.append("zone_loss_below_majority")
        out[key]={"state":"review" if issues else "ready","issues":issues,
                  "configured_voters":len(members),"healthy_voters":healthy,
                  "majority":majority,"healthy_voters_after_zone_loss":surviving}
    return out

def main():
    parser=argparse.ArgumentParser(description="Review saved voter placement and healthy majority after each zone loss.")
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
