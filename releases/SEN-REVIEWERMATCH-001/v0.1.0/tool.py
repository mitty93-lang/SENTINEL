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
    fields(data,"schema portfolios")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    out={}
    for p in collection(data["portfolios"]):
        fields(p,"portfolio reviewers engagements")
        key=word(p["portfolio"]); rs=collection(p["reviewers"]); es=collection(p["engagements"])
        if key in out or len(rs)*len(es)>20000 or len(es)>400: raise ValueError("Invalid portfolio")
        rspec={}
        for r in rs:
            fields(r,"reviewer capacity skills")
            k=word(r["reviewer"]); cap=r["capacity"]
            if k in rspec or type(cap) is not int or not 0<=cap<=400: raise ValueError("Invalid reviewer")
            rspec[k]=(cap,{word(s) for s in collection(r["skills"])})
        edges={}
        for e in es:
            fields(e,"engagement skill excluded")
            k,skill=word(e["engagement"]),word(e["skill"])
            if k in edges or not isinstance(e["excluded"],list): raise ValueError("Invalid engagement")
            deny={word(x) for x in e["excluded"]}
            if not deny<=rspec.keys(): raise ValueError("Unknown reviewer exclusion")
            edges[k]=sorted(r for r,(cap,skills) in rspec.items() if cap and r not in deny and skill in skills)
        use=defaultdict(set); matched={}
        for k in sorted(edges):
            q=deque([k]); seen={k}; prev={}; free=None
            while q and free is None:
                j=q.popleft()
                for r in edges[j]:
                    if r in prev: continue
                    prev[r]=j
                    if len(use[r])<rspec[r][0]: free=r; break
                    for e in sorted(use[r]-seen):
                        seen.add(e); q.append(e)
            while free is not None:
                j=prev[free]; old=matched.get(j)
                if old is not None: use[old].remove(j)
                use[free].add(j); matched[j]=free; free=old
        missing=sorted(edges.keys()-matched.keys())
        out[key]={"state":"review" if missing else "ready","assignments":matched,"unassigned":missing,"without_eligible_reviewer":[j for j in missing if not edges[j]]}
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
