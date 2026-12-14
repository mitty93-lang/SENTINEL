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
    fields(data,"schema plans")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    def minutes(x):
        if type(x) is not int or not 0<=x<=1000000: raise ValueError("Invalid minutes")
        return x
    out={}
    for p in collection(data["plans"]):
        fields(p,"plan deadline_minutes stages")
        k=word(p["plan"]); deadline=minutes(p["deadline_minutes"])
        if k in out: raise ValueError("Duplicate plan")
        nodes={}
        for r in collection(p["stages"]):
            fields(r,"stage duration_minutes depends_on")
            s=word(r["stage"]); ds=r["depends_on"]
            if s in nodes or not isinstance(ds,list) or len(ds)>100: raise ValueError("Invalid stage")
            ds=[word(x) for x in ds]
            if len(set(ds))!=len(ds): raise ValueError("Repeated dependency")
            nodes[s]=(minutes(r["duration_minutes"]),ds)
        remaining={}; followers=defaultdict(list); finishes={}; parent={}
        for s,(_,ds) in nodes.items():
            remaining[s]=len(ds)
            for d in ds:
                if d not in nodes: raise ValueError("Unknown prerequisite")
                followers[d].append(s)
        q=deque(s for s in sorted(nodes) if remaining[s]==0)
        while q:
            s=q.popleft(); n,ds=nodes[s]
            best=max(ds,key=lambda d:(finishes[d],d)) if ds else None
            parent[s]=best
            finishes[s]=n+(finishes[best] if best else 0)
            for f in followers[s]:
                remaining[f]-=1
                if remaining[f]==0: q.append(f)
        if len(finishes)!=len(nodes): raise ValueError("Prerequisite cycle")
        last=max(finishes,key=lambda s:(finishes[s],s)); horizon=finishes[last]; path=[]
        while last is not None:
            path.append(last); last=parent[last]
        out[k]={"state":"ready" if horizon<=deadline else "review","earliest_finish_minutes":horizon,"critical_path":list(reversed(path)),"deadline_margin_minutes":deadline-horizon,"stage_finish_minutes":finishes}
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
