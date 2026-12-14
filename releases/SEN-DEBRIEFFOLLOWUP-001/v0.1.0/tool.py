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
    from collections import deque
    fields(data,"schema as_of actions receipts")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    today=day(data["as_of"])
    jobs={}
    for x in collection(data["actions"]):
        fields(x,"action assigned_on due_on owner prerequisites")
        k=word(x["action"])
        start,end=day(x["assigned_on"]),day(x["due_on"])
        if k in jobs or start>today or start>end or not isinstance(x["prerequisites"],list) or len(x["prerequisites"])>500: raise ValueError("Invalid follow-up")
        prereqs=[word(v) for v in x["prerequisites"]]
        if len(prereqs)!=len(set(prereqs)): raise ValueError("Duplicate prerequisite")
        jobs[k]=(start,end,word(x["owner"]),prereqs)
    pending={}
    followers=defaultdict(list)
    edges=0
    for k,(_,_,_,prereqs) in jobs.items():
        pending[k]=len(prereqs)
        edges+=len(prereqs)
        if edges>100000: raise ValueError("Too many prerequisite edges")
        for p in prereqs:
            if p not in jobs: raise ValueError("Missing prerequisite")
            followers[p].append(k)
    queue=deque(k for k,n in pending.items() if n==0)
    order=[]
    while queue:
        k=queue.popleft(); order.append(k)
        for f in followers[k]:
            pending[f]-=1
            if pending[f]==0: queue.append(f)
    if len(order)!=len(jobs): raise ValueError("Prerequisites contain a cycle")
    review={}
    for r in collection(data["receipts"]):
        fields(r,"action closed_on reviewer disposition")
        k=word(r["action"]); t=day(r["closed_on"])
        if k not in jobs or k in review or t>today or r["disposition"] not in ("accepted","held"): raise ValueError("Invalid closure receipt")
        review[k]=(t,word(r["reviewer"]),r["disposition"])
    out={}
    valid={}
    for k in order:
        start,end,owner,prereqs=jobs[k]
        receipt=review.get(k)
        issues=[]
        blocked=sorted(p for p in prereqs if p not in valid or receipt and valid[p]>receipt[0])
        if blocked: issues.append("prerequisite_not_closed_in_time")
        if receipt is None: issues.append("followup_overdue" if today>end else "followup_open")
        else:
            t,who,disposition=receipt
            if t<start: issues.append("closure_before_assignment")
            if t>end: issues.append("late_closure")
            if who==owner: issues.append("self_verification")
            if disposition=="held": issues.append("closure_held")
            if not any(i!="late_closure" for i in issues): valid[k]=t
        out[k]={"state":"review" if issues else "ready","issues":issues,"blocking_actions":blocked,"due_on":end.isoformat()}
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
