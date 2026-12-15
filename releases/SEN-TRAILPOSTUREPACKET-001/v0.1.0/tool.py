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
    fields(data,"schema as_of max_age_days configuration status")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    now=day(data["as_of"]); maxage=data["max_age_days"]
    if type(maxage) is not int or not 0<=maxage<=365: raise ValueError("Invalid age policy")
    def index(key, controls):
        records={}
        rows=data[key]
        if not isinstance(rows,list) or len(rows)>20000: raise ValueError("Invalid evidence list")
        for row in rows:
            fields(row,"trail observed "+" ".join(controls))
            ident=word(row["trail"]); observed=day(row["observed"])
            if ident in records or observed>now: raise ValueError("Duplicate or future receipt")
            values={k:row[k] for k in controls}
            if any(v is not None and type(v) is not bool for v in values.values()):
                raise ValueError("Invalid declared state")
            records[ident]=((now-observed).days,values)
        return records
    cfg=index("configuration",("IsMultiRegionTrail","LogFileValidationEnabled"))
    status=index("status",("IsLogging",))
    if not cfg and not status: raise ValueError("No evidence")
    out={}
    for k in sorted(cfg.keys()|status.keys()):
        issues=[]; ages={}
        for name, rows in (("configuration",cfg),("status",status)):
            if k not in rows:
                issues.append(name+"_missing")
                continue
            age,values=rows[k]; ages[name]=age
            if age>maxage: issues.append(name+"_stale")
            for control,value in values.items():
                if value is False: issues.append(control+"_disabled")
                elif value is None: issues.append(control+"_unknown")
        out[k]={"state":"review" if issues else "ready","issues":issues,"age_days":ages}
    return out

def main():
    parser=argparse.ArgumentParser(description="Review separate saved CloudTrail configuration and logging-status receipts.")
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
