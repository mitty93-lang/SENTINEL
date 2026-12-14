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
    fields(data,"schema as_of zones dependences reviews")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    as_of=day(data["as_of"])
    owners={}
    for z in collection(data["zones"]):
        fields(z,"zone owner")
        k,o=word(z["zone"]),word(z["owner"])
        if k in owners: raise ValueError("Duplicate zone")
        owners[k]=o
    edges={}
    for d in collection(data["dependences"]):
        fields(d,"dependency source_zone receiving_zone version last_changed")
        k,a,b=(word(d[x]) for x in ("dependency","source_zone","receiving_zone"))
        t=day(d["last_changed"])
        if k in edges or a==b or a not in owners or b not in owners or t>as_of: raise ValueError("Invalid inter-zone dependency")
        edges[k]=(a,b,word(d["version"]),t)
    signs=defaultdict(dict)
    for s in collection(data["reviews"]):
        fields(s,"dependency role recorded_on expires_on version reviewer outcome")
        k,role=word(s["dependency"]),word(s["role"])
        start,end=day(s["recorded_on"]),day(s["expires_on"])
        if k not in edges or role not in ("source","receiving","independent") or role in signs[k] or not start<=as_of or end<start or s["outcome"] not in ("approve","hold"): raise ValueError("Invalid decision")
        signs[k][role]=(start,end,word(s["version"]),word(s["reviewer"]),s["outcome"])
    result={}
    for k,(a,b,version,changed) in sorted(edges.items()):
        expected={"source":owners[a],"receiving":owners[b]}
        issues=[]
        for role in ("source","receiving","independent"):
            if role not in signs[k]:
                issues.append(role+"_missing")
                continue
            start,end,rev,reviewer,outcome=signs[k][role]
            if changed>start: issues.append(role+"_predates_change")
            if end<as_of: issues.append(role+"_expired")
            if rev!=version: issues.append(role+"_different_revision")
            if outcome=="hold": issues.append(role+"_on_hold")
            if role in expected and reviewer!=expected[role]: issues.append(role+"_wrong_owner")
            if role=="independent" and reviewer in expected.values(): issues.append(role+"_is_zone_owner")
        result[k]={"state":"review" if issues else "ready","issues":issues,"source_zone":a,"receiving_zone":b,"version":version}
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
