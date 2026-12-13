# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Compare approved segmentation policy with a saved abstract zone inventory."""
import argparse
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

def entries(data,limit):
    if not isinstance(data,list) or len(data)>limit:
        raise ValueError("Invalid list length")
    return data
def identifiers(data,limit):
    ids={word(x,r"[a-z][a-z0-9_-]{0,63}") for x in entries(data,limit)}
    if len(ids)!=len(data) or not ids:
        raise ValueError("Empty or duplicate zone or service identifiers")
    return ids
def reconcile(p):
    fields(p,"schema as_of zones services baseline exported exceptions")
    if type(p["schema"]) is not int or p["schema"]!=1:
        raise ValueError("Expected schema 1")
    cutoff=day(p["as_of"])
    zones,services=identifiers(p["zones"],256),identifiers(p["services"],1024)
    def key(r):
        a,b,s=[word(r[k],r"[a-z][a-z0-9_-]{0,63}") for k in ("source","destination","service")]
        if a not in zones or b not in zones or a==b or s not in services:
            raise ValueError("Expected distinct declared zones and a known service alias")
        return a,b,s
    baseline={}
    for r in entries(p["baseline"],50000):
        fields(r,"source destination service required")
        k=key(r)
        if type(r["required"]) is not bool or k in baseline:
            raise ValueError("Duplicate policy tuple or invalid required flag")
        baseline[k]=r["required"]
    exceptions={}
    for r in entries(p["exceptions"],50000):
        fields(r,"source destination service starts expires receipt")
        k=key(r)
        if k in baseline or k in exceptions:
            raise ValueError("Overlapping baseline and exception tuple or repeated exception")
        a,b=day(r["starts"]),day(r["expires"])
        if a>b:
            raise ValueError("Exception expires before it starts")
        exceptions[k]=(a,b,word(r["receipt"]))
    observed={}
    ids=set()
    for r in entries(p["exported"],50000):
        fields(r,"source destination service receipt")
        k=key(r)
        uid=word(r["receipt"])
        if k in observed or uid in ids:
            raise ValueError("Repeated observed tuple or receipt")
        ids.add(uid)
        observed[k]=uid
    if not baseline and not observed:
        raise ValueError("Empty baseline and export")
    findings=[]
    allowed_count=0
    exception_count=0
    for k in sorted(observed):
        if k in baseline:
            allowed_count+=1
            continue
        exception=exceptions.get(k)
        issue="not_in_baseline"
        if exception is not None:
            a,b,receipt=exception
            if a<=cutoff<=b:
                exception_count+=1
                continue
            issue="exception_not_yet_active" if cutoff<a else "exception_expired"
        findings.append({"code":issue,"source":k[0],"destination":k[1],"service":k[2],
                         "receipt":observed[k]})
    for k,required in sorted(baseline.items()):
        if required and k not in observed:
            findings.append({"code":"required_tuple_missing","source":k[0],"destination":k[1],"service":k[2]})
    return {"schema":1,"as_of":p["as_of"],"status":"review" if findings else "match",
            "counts":{"baseline_matched":allowed_count,"exception_matched":exception_count,"observed":len(observed)},
            "findings":findings}
def main():
    print(CREDIT,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("packet",type=Path)
    args=p.parse_args()
    try:
        packet,digest=read(args.packet)
        result=reconcile(packet)
    except (OSError,ValueError,RecursionError) as e:
        print("BoundaryGrid input rejected: "+(str(e) if type(e) is ValueError else type(e).__name__),file=sys.stderr)
        return 2
    result["input_sha256"]=digest
    print(json.dumps(result,indent=2,sort_keys=True))
    return int(result["status"]=="review")
if __name__=="__main__":
    sys.exit(main())
