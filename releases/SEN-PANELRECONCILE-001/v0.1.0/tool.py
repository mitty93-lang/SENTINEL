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
    fields(data,"schema as_of sections findings resolutions")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError()
    at=day(data["as_of"]); sections={}; notes={}; evidence=defaultdict(list); ignored=Counter()
    for x in collection(data["sections"]):
        fields(x,"id owner revision required"); k=word(x["id"]); refs=x["required"]
        if k in sections or not isinstance(refs,list) or not 1<=len(refs)<=128 or len({word(s) for s in refs})!=len(refs): raise ValueError()
        sections[k]=word(x["owner"]),word(x["revision"]),set(refs)
    for key in ("findings","resolutions"):
        if not isinstance(data[key],list) or len(data[key])>20000: raise ValueError()
    for x in data["findings"]:
        fields(x,"id section criterion revision reviewer date result"); i=word(x["id"]); k=word(x["section"]); crit=word(x["criterion"])
        rev=word(x["revision"]); who=word(x["reviewer"]); dt=day(x["date"]); verdict=x["result"]
        if i in notes or k not in sections or crit not in sections[k][2] or verdict not in ("pass","question","fail"): raise ValueError()
        row=(k,crit,dt,verdict,who); notes[i]=row
        if rev==sections[k][1] and who!=sections[k][0] and dt<=at: evidence[k,crit].append(i)
        else: ignored[k]+=1
    accepted={}; used=set()
    for x in data["resolutions"]:
        fields(x,"id note reviewer date"); rid=word(x["id"]); i=word(x["note"]); who=word(x["reviewer"]); dt=day(x["date"])
        if rid in used or i not in notes: raise ValueError()
        k,_,opened,verdict,reviewer=notes[i]
        if verdict=="pass" or who in (reviewer,sections[k][0]) or dt<opened: raise ValueError()
        used.add(rid)
        if dt<=at:
            if i in accepted: raise ValueError()
            accepted[i]=rid
    out={}
    for k,(owner,rev,criteria) in sorted(sections.items()):
        missing=[]; open_notes=[]; supported={}; resolved={}
        for crit in sorted(criteria):
            ids=evidence[k,crit]
            passes=sorted(i for i in ids if notes[i][3]=="pass")
            if not passes: missing.append(crit)
            else: supported[crit]=passes
            for i in ids:
                if notes[i][3]=="pass": continue
                if i in accepted: resolved[i]=accepted[i]
                else: open_notes.append(i)
        out[k]=dict(state="review" if missing or open_notes else "ready",owner=owner,revision=rev,missing_checks=missing,
                    unresolved_notes=sorted(open_notes),covered_criteria=supported,resolved_notes=resolved,ignored_notes=ignored[k])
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
