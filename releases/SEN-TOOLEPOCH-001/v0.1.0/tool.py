# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Audit saved software installation inventory against support lifecycle records."""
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

def rows(x):
    if not isinstance(x,list) or len(x)>20000:
        raise ValueError("Expected up to 20000 records per list")
    return x

def reference(row):
    return tuple(word(row[k],r"[a-z0-9][a-z0-9_.-]{0,63}") for k in ("product","channel","version"))

def audit(p):
    fields(p,"schema as_of horizon_days inventory support")
    if type(p["schema"]) is not int or p["schema"]!=1:
        raise ValueError("Expected schema 1")
    now=day(p["as_of"])
    horizon=p["horizon_days"]
    if type(horizon) is not int or not 0<=horizon<=365:
        raise ValueError("Expected horizon of 0 to 365 days")
    policy={}
    for row in rows(p["support"]):
        fields(row,"product channel version support_end receipt")
        k=reference(row)
        if k in policy:
            raise ValueError("Repeated product, channel and version support row")
        policy[k]=(day(row["support_end"]),word(row["receipt"]))
    instances=[]
    seen=set()
    counts=Counter()
    for row in rows(p["inventory"]):
        fields(row,"id system product channel version")
        uid,system=word(row["id"]),word(row["system"])
        k=reference(row)
        if uid in seen:
            raise ValueError("Repeated inventory record")
        seen.add(uid)
        record=policy.get(k)
        remain=None if record is None else (record[0]-now).days
        if remain is None:
            status="no_support_record"
        elif remain<0:
            status="out_of_support"
        elif remain<=horizon:
            status="ending_soon"
        else:
            status="supported"
        counts[status]+=1
        instances.append({"id":uid,"system":system,"product":k[0],"channel":k[1],"version":k[2],
                          "status":status,"days_remaining":remain,
                          "support_end":record[0].isoformat() if record else None,
                          "support_receipt":record[1] if record else None})
    if not instances:
        raise ValueError("No installation evidence included")
    return {"schema":1,"as_of":p["as_of"],"horizon_days":horizon,"counts":dict(sorted(counts.items())),
            "status":"review" if counts.get("supported",0)<len(instances) else "match",
            "inventory":sorted(instances,key=lambda r:r["id"])}

def main():
    print(CREDIT,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("packet",type=Path)
    args=p.parse_args()
    try:
        data,digest=read(args.packet)
        report=audit(data)
    except (OSError,ValueError,RecursionError) as e:
        print("ToolEpoch input rejected: "+(str(e) if type(e) is ValueError else type(e).__name__),file=sys.stderr)
        return 2
    report["input_sha256"]=digest
    print(json.dumps(report,indent=2,sort_keys=True))
    return int(report["status"]=="review")
if __name__=="__main__":
    sys.exit(main())
