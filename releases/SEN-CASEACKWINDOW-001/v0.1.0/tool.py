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
    from datetime import datetime
    fields(data,"schema as_of cases")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    def time(value):
        return datetime.strptime(word(value,r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}Z"),"%Y-%m-%dT%H:%MZ")
    now=time(data["as_of"]); out={}
    for c in collection(data["cases"]):
        fields(c,"id intake_utc ack_utc limit_minutes")
        k=word(c["id"]); start=time(c["intake_utc"]); target=c["limit_minutes"]
        if k in out or start>now or type(target) is not int or not 1<=target<=5256000:
            raise ValueError("Invalid case")
        ack=c["ack_utc"]
        if ack is None:
            age=int((now-start).total_seconds())//60
            classification="overdue_unacknowledged" if age>target else "pending_within_window"
            elapsed=None
        else:
            seen=time(ack)
            if not start<=seen<=now: raise ValueError("Invalid acknowledgment chronology")
            age=int((seen-start).total_seconds())//60
            classification="acknowledged_late" if age>target else "acknowledged_on_time"
            elapsed=age
        out[k]={"state":"review" if classification in ("acknowledged_late","overdue_unacknowledged") else "ready",
                "classification":classification,"elapsed_minutes":elapsed,
                "minutes_past_limit":max(age-target,0)}
    return out

def main():
    parser=argparse.ArgumentParser(description="CaseAckWindow: offline evidence review.")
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
