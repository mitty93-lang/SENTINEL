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
    fields(data,"schema plans")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    def count(v):
        if type(v) is not int or not 0<=v<=10**9: raise ValueError("Invalid nonnegative budget")
        return v
    plans=collection(data["plans"])
    if len(plans)>50: raise ValueError("Too many plans")
    result={}
    for p in plans:
        fields(p,"plan currency_minor_cap staff_minutes_cap groups")
        key=word(p["plan"]); cash=count(p["currency_minor_cap"]); time=count(p["staff_minutes_cap"])
        groups=collection(p["groups"])
        if key in result or len(groups)>50: raise ValueError("Duplicate or oversized plan")
        seen_groups=set(); seen_options=set()
        frontier=[(0,0,())]; attempts=0
        for g in groups: fields(g,"group options")
        for g in sorted(groups,key=lambda x:word(x["group"])):
            group=word(g["group"]); options=collection(g["options"])
            if group in seen_groups or len(options)>250: raise ValueError("Duplicate or oversized option group")
            seen_groups.add(group); current=[]
            for o in options:
                fields(o,"option money_minor staff_minutes")
                label=word(o["option"])
                if label in seen_options: raise ValueError("Duplicate option")
                seen_options.add(label)
                current.append((count(o["money_minor"]),count(o["staff_minutes"]),label))
            attempts+=len(frontier)*len(current)
            if attempts>250000: raise ValueError("Plan exceeds search budget")
            best={}
            for m,t,chosen in frontier:
                for dm,dt,label in current:
                    pair=(m+dm,t+dt)
                    candidate=chosen+(label,)
                    if pair not in best or candidate<best[pair]: best[pair]=candidate
            frontier=[]; lowest_time=None
            for m,t in sorted(best):
                if lowest_time is None or t<lowest_time:
                    frontier.append((m,t,best[m,t]))
                    lowest_time=t
            if len(frontier)>5000: raise ValueError("Plan exceeds frontier size")
        feasible=sum(m<=cash and t<=time for m,t,_ in frontier)
        result[key]={"state":"ready" if feasible else "review","feasible_count_on_frontier":feasible,"frontier":[{"money_minor":m,"staff_minutes":t,"options":list(labels)} for m,t,labels in frontier]}
    return result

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
