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
    from fractions import Fraction
    fields(data,"schema minimum_sample published_measurements comparisons")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    minimum=data["minimum_sample"]
    if type(minimum) is not int or not 1<=minimum<=1000000: raise ValueError("Invalid sample floor")
    src={}
    for r in collection(data["published_measurements"]):
        fields(r,"record source_edition quarter market_segment definition status numerator denominator")
        k=word(r["record"])
        quarter=word(r["quarter"],r"[0-9]{4}-q[1-4]")
        segment=word(r["market_segment"])
        definition=word(r["definition"])
        edition=word(r["source_edition"])
        n,d=r["numerator"],r["denominator"]
        if k in src or r["status"] not in ("reported","suppressed","not-collected"): raise ValueError("Invalid source observation")
        if r["status"]=="reported":
            if type(n) is not int or type(d) is not int or not 0<=n<=d<=1000000000 or d==0: raise ValueError("Invalid published measurement")
        elif n is not None or d is not None: raise ValueError("Unreported measurement must not carry counts")
        src[k]=(edition,quarter,segment,definition,r["status"],n,d)
    out={}
    for p in collection(data["comparisons"]):
        fields(p,"comparison baseline followup")
        k,a,b=(word(p[x]) for x in ("comparison","baseline","followup"))
        if k in out or not a in src or not b in src or a==b: raise ValueError("Invalid comparison")
        left,right=src[a],src[b]
        issues=[]
        if left[1]>=right[1]: issues.append("period_not_increasing")
        if left[2:4]!=right[2:4]: issues.append("measurement_definition_changed")
        for side,val in (("baseline",left),("followup",right)):
            if val[4]!="reported": issues.append(side+"_"+val[4])
            elif val[6]<minimum: issues.append(side+"_sample_below_floor")
        delta=None
        if not issues:
            delta=(Fraction(right[5],right[6])-Fraction(left[5],left[6]))*100
        out[k]={"state":"review" if issues else "ready","issues":issues,"source_editions":[left[0],right[0]],"percentage_point_change":round(float(delta),6) if delta is not None else None,"exact_percentage_point_change":str(delta) if delta is not None else None}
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
