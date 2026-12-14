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
    import xml.etree.ElementTree as ET
    fields(data,"baseline candidate policy")
    fields(data["policy"],"max_increase_percent minimum_increase_us")
    pct,floor=data["policy"]["max_increase_percent"],data["policy"]["minimum_increase_us"]
    if type(pct) is not int or not 0<=pct<=10000 or type(floor) is not int or not 0<=floor<=10**12: raise ValueError("Invalid policy")
    def parse(s):
        if not isinstance(s,str) or len(s)>2*1024*1024 or "<!" in s: raise ValueError("Plain bounded JUnit XML required")
        try: tree=ET.fromstring(s)
        except ET.ParseError as e: raise ValueError("Malformed XML") from e
        if tree.tag not in ("testsuites","testsuite"): raise ValueError("Expected JUnit root")
        rows={}
        for r in tree.iter("testcase"):
            if len(rows)>=20000: raise ValueError("Too many cases")
            k=tuple(word(r.get(x),r"[A-Za-z0-9_.-]{1,128}") for x in ("classname","name"))
            if k in rows: raise ValueError("Duplicate testcase")
            st=next((v for v in ("error","failure","skipped") if r.find(v) is not None),"passed")
            duration=word(r.get("time"),r"[0-9]{1,7}(?:\.[0-9]{1,6})?")
            whole,_,frac=duration.partition(".")
            rows[k]=(1000000*int(whole)+int(frac.ljust(6,"0")),st)
        if not rows: raise ValueError("No testcase records")
        return rows
    old,new=parse(data["baseline"]),parse(data["candidate"])
    out={}
    for k in sorted(old.keys()|new.keys()):
        a,b=old.get(k),new.get(k); issues=[]; delta=None
        if a is None: issues.append("new_without_baseline")
        if b is None: issues.append("missing_candidate")
        for side,row in (("baseline",a),("candidate",b)):
            if row and row[1]!="passed": issues.append(side+"_"+row[1])
        if a and b and a[1]==b[1]=="passed":
            delta=b[0]-a[0]
            if delta>0 and delta>=floor and 100*delta>pct*a[0]: issues.append("timing_regression")
        out["/".join(k)]={"state":"review" if issues else "ready","delta_us":delta,"issues":issues}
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
