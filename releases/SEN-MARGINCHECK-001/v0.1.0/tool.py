# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Compare saved operational timing evidence against control limits."""
import argparse
from collections import Counter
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

def rows(value):
    if not isinstance(value,list) or len(value)>10000:
        raise ValueError("Expected up to 10000 entries")
    return value
def ms(value,units):
    if type(value) is not int or not 0<=value<=10**9 or units not in ("ms","s"):
        raise ValueError("Expected a bounded nonnegative integer in ms or s")
    return value*(1000 if units=="s" else 1)
def audit(p):
    fields(p,"schema as_of controls evidence")
    if type(p["schema"]) is not int or p["schema"]!=1:
        raise ValueError("Expected schema 1")
    now=day(p["as_of"])
    controls={}
    for c in rows(p["controls"]):
        fields(c,"id min max unit age_days")
        key=word(c["id"])
        lo,hi=ms(c["min"],c["unit"]),ms(c["max"],c["unit"])
        span=c["age_days"]
        if key in controls or lo>hi or type(span) is not int or not 0<=span<=3660:
            raise ValueError("Invalid duration limit, age or duplicate control")
        controls[key]=(lo,hi,span)
    if not controls:
        raise ValueError("No approved controls supplied")
    findings={}
    seen=set()
    for e in rows(p["evidence"]):
        fields(e,"control date receipt duration uncertainty unit")
        key,uid=word(e["control"]),word(e["receipt"])
        if key not in controls or key in findings or uid in seen:
            raise ValueError("Expected one unique receipt per declared control")
        seen.add(uid)
        value,error=ms(e["duration"],e["unit"]),ms(e["uncertainty"],e["unit"])
        findings[key]=(day(e["date"]),uid,max(0,value-error),value+error)
    results=[]
    for key,(lo,hi,age) in sorted(controls.items()):
        record=findings.get(key)
        interval=None
        receipt=None
        if record is None:
            code="missing"
        else:
            when,receipt,a,b=record
            if when>now:
                code="future"
            elif (now-when).days>age:
                code="stale"
            else:
                interval=[a,b]
                if lo<=a<=b<=hi:
                    code="within"
                elif b<lo or a>hi:
                    code="outside"
                else:
                    code="uncertain_overlap"
        results.append({"control":key,"receipt":receipt,"status":code,"observed_interval_ms":interval})
    tallies=Counter(r["status"] for r in results)
    return {"schema":1,"as_of":p["as_of"],"status":"match" if tallies["within"]==len(results) else "review",
            "counts":dict(sorted(tallies.items())),"controls":results}
def main():
    print(CREDIT,file=sys.stderr)
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("packet",type=Path)
    args=parser.parse_args()
    try:
        packet,digest=read(args.packet)
        result=audit(packet)
    except (OSError,ValueError,RecursionError) as e:
        print("MarginCheck rejected input: "+(str(e) if type(e) is ValueError else type(e).__name__),file=sys.stderr)
        return 2
    result["input_sha256"]=digest
    print(json.dumps(result,indent=2,sort_keys=True))
    return int(result["status"]=="review")
if __name__=="__main__":
    sys.exit(main())
