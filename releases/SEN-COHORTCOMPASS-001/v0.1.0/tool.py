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
    fields(data,"schema as_of cohorts modules completion")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    today=day(data["as_of"])
    modules={}
    for r in collection(data["modules"]):
        fields(r,"module revision minimum_score expires_after_days")
        k=word(r["module"]); score,age=r["minimum_score"],r["expires_after_days"]
        if k in modules or type(score) is not int or type(age) is not int or not 0<=score<=100 or not 1<=age<=3650: raise ValueError("Invalid module policy")
        modules[k]=(word(r["revision"]),score,age)
    cohorts={}
    for c in collection(data["cohorts"]):
        fields(c,"cohort assigned_on due_on required")
        k=word(c["cohort"]); start,end=day(c["assigned_on"]),day(c["due_on"])
        req=[word(p) for p in collection(c["required"])]
        if k in cohorts or start>today or end<start or len(req)!=len(set(req)) or not set(req)<=modules.keys(): raise ValueError("Invalid cohort plan")
        cohorts[k]=(start,end,set(req))
    if sum(len(r[2]) for r in cohorts.values())>200000: raise ValueError("Training matrix too large")
    reports={}
    for r in collection(data["completion"]):
        fields(r,"cohort module revision verified_on score assigned_count completed_count")
        c,p=word(r["cohort"]),word(r["module"])
        when=day(r["verified_on"])
        score,size,done=(r[k] for k in ("score","assigned_count","completed_count"))
        if c not in cohorts or p not in cohorts[c][2] or (c,p) in reports or not cohorts[c][0]<=when<=today or any(type(v) is not int for v in (score,size,done)) or not 0<=score<=100 or not 0<=done<=size<=1000000 or size==0: raise ValueError("Invalid completion evidence")
        reports[c,p]=(word(r["revision"]),when,score,size,done)
    out={}
    for k,(_,due,required) in sorted(cohorts.items()):
        issues={}; details={}
        for p in sorted(required):
            v,score,age=modules[p]; r=reports.get((k,p)); flags=[]
            if r is None: flags.append("overdue" if today>due else "pending")
            else:
                if r[0]!=v: flags.append("old_revision")
                if r[1]>due: flags.append("recorded_after_due_date")
                if (today-r[1]).days>age: flags.append("completion_expired")
                if r[2]<score: flags.append("score_below_threshold")
                if r[3]!=r[4]: flags.append("cohort_not_complete")
                details[p]={"assigned":r[3],"completed":r[4]}
            if flags: issues[p]=flags
        out[k]={"state":"review" if issues else "ready","module_issues":issues,"counts":details}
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
