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
    from datetime import datetime,timezone,timedelta
    from bisect import bisect_left,bisect_right
    fields(data,"schema readback_hours attempts snapshots")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError()
    hours=data["readback_hours"]
    if type(hours) is not int or not 1<=hours<=72: raise ValueError()
    def instant(v):
        v=word(v,r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z")
        return datetime.fromisoformat(v[:-1]).replace(tzinfo=timezone.utc)
    builds=defaultdict(dict); attempts=defaultdict(list); used=set()
    for x in collection(data["attempts"]):
        fields(x,"id device started ended offered outcome"); i=word(x["id"]); dev=word(x["device"])
        start,end=instant(x["started"]),instant(x["ended"]); offered=word(x["offered"],r"[a-z0-9][a-z0-9_.-]{0,127}")
        if i in used or x["outcome"] not in ("completed","failed","stalled") or end<start: raise ValueError()
        used.add(i); attempts[dev].append((start,end,i,offered,x["outcome"]))
    if not isinstance(data["snapshots"],list) or len(data["snapshots"])>20000: raise ValueError()
    for x in data["snapshots"]:
        fields(x,"device observed build"); dev=word(x["device"]); dt=instant(x["observed"])
        label=word(x["build"],r"[a-z0-9][a-z0-9_.-]{0,127}")
        if dev not in attempts or dt in builds[dev]: raise ValueError()
        builds[dev][dt]=label
    out={}
    for dev,rows in attempts.items():
        rows.sort(); times=sorted(builds[dev])
        for pos,(start,end,i,offer,result) in enumerate(rows):
            nxt=rows[pos+1][0] if pos+1<len(rows) else None
            if nxt is not None and nxt<=end: raise ValueError()
            lo=bisect_left(times,start)-1; hi=bisect_right(times,end)
            baseline=times[lo] if lo>=0 else None
            seen=times[hi] if hi<len(times) and times[hi]-end<=timedelta(hours=hours) and (nxt is None or times[hi]<nxt) else None
            before=builds[dev].get(baseline); after=builds[dev].get(seen)
            if after is None: status="missing-post-attempt-build"
            elif before is None: status="missing-baseline"
            elif after==offer and before==offer: status="offered-build-already-present"
            elif after==offer and result=="completed": status="reported-and-observed-transition"
            elif after==before and result!="completed": status="reported-noncompletion-no-change"
            else: status="reported-outcome-and-build-disagree"
            state="recorded" if status in ("offered-build-already-present","reported-and-observed-transition","reported-noncompletion-no-change") else "review"
            out[i]=dict(state=state,status=status,offered=offer,reported=result,before=before,after=after,
                        observed_before=None if baseline is None else baseline.isoformat(),observed_after=None if seen is None else seen.isoformat())
    return out

def main():
    parser=argparse.ArgumentParser(description="Compare administrative application access declarations with approved operation rules.")
    parser.add_argument("packet",type=Path); args=parser.parse_args()
    print(CREDIT,file=sys.stderr)
    try:
        data,digest=read(args.packet); rows=audit(data)
    except (OSError,ValueError,RecursionError):
        print("Invalid packet",file=sys.stderr); return 2
    n=sum(x["state"]=="review" for x in rows.values())
    print(json.dumps(dict(rows=rows,input_sha256=digest,needs_review=n),sort_keys=True))
    return int(bool(n))
if __name__=="__main__": sys.exit(main())
