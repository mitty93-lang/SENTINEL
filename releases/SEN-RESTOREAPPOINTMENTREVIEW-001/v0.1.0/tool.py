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
    from datetime import datetime,timedelta
    fields(data,"schema drills")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    def stamp(x):
        return datetime.strptime(word(x,r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}Z"),"%Y-%m-%dT%H:%MZ")
    def windows(rows):
        if not isinstance(rows,list) or len(rows)>2000: raise ValueError("Invalid calendar")
        raw=[]
        for r in rows:
            fields(r,"from until")
            a,b=stamp(r["from"]),stamp(r["until"])
            if a>=b: raise ValueError("Inverted or empty availability")
            raw.append((a,b))
        merged=[]
        for a,b in sorted(raw):
            if merged and a<=merged[-1][1]: merged[-1]=(merged[-1][0],max(b,merged[-1][1]))
            else: merged.append((a,b))
        return merged
    out={}
    for r in collection(data["drills"]):
        fields(r,"id required_minutes calendar_a calendar_b")
        k=word(r["id"]); duration=r["required_minutes"]
        if k in out or type(duration) is not int or not 1<=duration<=10080: raise ValueError("Invalid drill")
        a,b=windows(r["calendar_a"]),windows(r["calendar_b"]); i=j=0
        best=0; first=None
        while i<len(a) and j<len(b):
            lo=max(a[i][0],b[j][0]); hi=min(a[i][1],b[j][1])
            minutes=max(0,(hi-lo)//timedelta(minutes=1))
            best=max(best,minutes)
            if first is None and minutes>=duration: first=lo.strftime("%Y-%m-%dT%H:%MZ")
            if a[i][1]<=b[j][1]: i+=1
            else: j+=1
        out[k]={"state":"ready" if first else "review","longest_common_minutes":best,
                "first_compatible_start_utc":first,"has_calendar_a":bool(a),"has_calendar_b":bool(b)}
    return out

def main():
    parser=argparse.ArgumentParser(description="RestoreAppointmentReview: offline evidence review.")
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
