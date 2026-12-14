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
    from fractions import Fraction
    fields(data,"schema as_of courses cohorts")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError()
    at=day(data["as_of"]); courses={}; out={}
    def limit(n,lo,hi):
        if type(n) is not int or not lo<=n<=hi: raise ValueError()
        return n
    for x in collection(data["courses"]):
        fields(x,"id minimum_group min_retention_basis_points max_loss_basis_points day_min day_max")
        k=word(x["id"]); lower=limit(x["day_min"],1,366); upper=limit(x["day_max"],lower,366)
        if k in courses: raise ValueError()
        courses[k]=(limit(x["minimum_group"],1,10**7),limit(x["min_retention_basis_points"],0,10000),
                    limit(x["max_loss_basis_points"],0,10000),lower,upper)
    def result(x):
        fields(x,"on tested passed"); tested=limit(x["tested"],0,10**7)
        return day(x["on"]),tested,limit(x["passed"],0,tested)
    for x in collection(data["cohorts"]):
        fields(x,"id course finished initial followup"); i=word(x["id"]); k=word(x["course"]); completed=day(x["finished"])
        if i in out or k not in courses or completed>at: raise ValueError()
        size,threshold,loss,lower,upper=courses[k]
        first,n,p=result(x["initial"])
        if first!=completed: raise ValueError()
        follow=x["followup"]; notes=[]; retained=None; delta=None; start_rate=Fraction(10000*p,n) if n>=size else None
        if start_rate is None: notes.append("initial-denominator-too-small")
        remaining=upper-(at-completed).days
        status="measured"
        if follow is None:
            status="pending" if remaining>=0 else "followup-missing"
            if remaining<0: notes.append("followup-missing")
        else:
            done,count,passed=result(follow)
            if done<completed or done>at: raise ValueError()
            if not lower<=(done-completed).days<=upper: notes.append("followup-outside-window")
            if count<size: notes.append("followup-denominator-too-small")
            else:
                after=Fraction(10000*passed,count); retained=str(after)
                if after<threshold: notes.append("retention-below-threshold")
                if start_rate is not None:
                    change=after-start_rate; delta=str(change)
                    if -change>loss: notes.append("drop-exceeds-limit")
        out[i]=dict(state="review" if notes else "ready",course=k,status=status,issues=notes,days_until_deadline=remaining,
                    initial_basis_points=None if start_rate is None else str(start_rate),followup_basis_points=retained,change_basis_points=delta)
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
