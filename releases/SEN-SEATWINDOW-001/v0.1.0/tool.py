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
    fields(data,"schema rooms bookings")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    def mins(x):
        x=word(x,r"[0-9]{2}:[0-9]{2}")
        h,m=map(int,x.split(":"))
        if not (0<=h<24 and 0<=m<60 or h==24 and m==0): raise ValueError("Invalid UTC time")
        return h*60+m
    def utc(x): return "%02d:%02d"%(x//60,x%60)
    def seats(row,total,access):
        n,a=row[total],row[access]
        if type(n) is not int or type(a) is not int or not 0<=a<=n<=10000 or n<1: raise ValueError("Invalid seat count")
        return n,a
    rooms={}
    for r in collection(data["rooms"]):
        fields(r,"room seat_capacity accessible_capacity")
        k=word(r["room"])
        if k in rooms: raise ValueError("Duplicate resource")
        rooms[k]=seats(r,"seat_capacity","accessible_capacity")
    events=defaultdict(lambda:defaultdict(lambda:[0,0]))
    seen=set()
    for b in collection(data["bookings"]):
        fields(b,"booking room day start_utc end_utc seats accessible_seats")
        k,r=word(b["booking"]),word(b["room"])
        d=day(b["day"]).isoformat(); lo,hi=mins(b["start_utc"]),mins(b["end_utc"])
        n,a=seats(b,"seats","accessible_seats")
        if k in seen or r not in rooms or lo>=hi: raise ValueError("Invalid or duplicate booking")
        seen.add(k)
        for t,s in ((lo,1),(hi,-1)):
            e=events[r,d][t]
            e[0]+=s*n; e[1]+=s*a
    by_resource=defaultdict(dict)
    for (r,d),event in sorted(events.items()):
        cap,access=rooms[r]; values=sorted(event); total=adapted=0
        conflicts=[]; peak=peak_adapted=0
        for start,end in zip(values,values[1:]):
            dt,da=event[start]
            total+=dt; adapted+=da
            peak=max(peak,total); peak_adapted=max(peak_adapted,adapted)
            excess=(max(0,total-cap),max(0,adapted-access))
            if any(excess):
                if conflicts and conflicts[-1][1]==start and conflicts[-1][2:]==excess:
                    conflicts[-1]=(conflicts[-1][0],end,*excess)
                else: conflicts.append((start,end,*excess))
        by_resource[r][d]={"peak_seats":peak,"peak_accessible_seats":peak_adapted,"shortfalls":[{"from_utc":utc(a),"until_utc":utc(b),"seats":n,"accessible_seats":p} for a,b,n,p in conflicts]}
    return {r:{"state":"review" if any(e["shortfalls"] for e in by_resource[r].values()) else "ready","days":by_resource[r]} for r in sorted(rooms)}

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
