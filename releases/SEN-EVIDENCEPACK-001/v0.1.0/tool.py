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
    fields(data,"schema as_of controls documents")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError()
    at=day(data["as_of"]); controls={}; docs=defaultdict(list); seen=set()
    for x in collection(data["controls"]):
        fields(x,"id owner required"); k=word(x["id"]); owner=word(x["owner"])
        if k in controls or not isinstance(x["required"],list) or not 1<=len(x["required"])<=64: raise ValueError()
        required={word(v) for v in x["required"]}
        if len(required)!=len(x["required"]): raise ValueError()
        controls[k]=owner,required
    if not isinstance(data["documents"],list) or len(data["documents"])>20000: raise ValueError()
    for x in data["documents"]:
        fields(x,"id control kind status reviewed expires"); i=word(x["id"]); k=word(x["control"]); v=word(x["kind"]); r=day(x["reviewed"]); e=day(x["expires"])
        if i in seen or k not in controls or v not in controls[k][1] or x["status"] not in ("accepted","rejected") or e<r: raise ValueError()
        seen.add(i)
        if r<=at: docs[k,v].append((r,e,x["status"],i))
    out={}
    for k,(owner,required) in sorted(controls.items()):
        needs=[]; included={}
        for kind in sorted(required):
            records=docs[k,kind]
            if not records: needs.append(dict(kind=kind,issue="absent")); continue
            latest=max(y[0] for y in records); chosen=[y for y in records if y[0]==latest]
            chosen_ids=sorted(y[3] for y in chosen)
            if any(y[2]=="rejected" for y in chosen):
                needs.append(dict(kind=kind,issue="rejected-or-conflicting",receipt_ids=chosen_ids))
            elif all(y[1]<at for y in chosen):
                needs.append(dict(kind=kind,issue="expired",receipt_ids=chosen_ids))
            else:
                included[kind]=sorted(y[3] for y in chosen if y[1]>=at)
        out[k]=dict(state="review" if needs else "ready",owner=owner,complete=not needs,receipt_ids=included,blockers=needs)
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
