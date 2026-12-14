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
    fields(data,"schema as_of deliverables receipts approvals")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError()
    at=day(data["as_of"]); required={}; receipts={}; by=defaultdict(list); votes=defaultdict(dict)
    for x in collection(data["deliverables"]):
        fields(x,"id owner digest max_age_days min_approvals")
        k=word(x["id"]); age=x["max_age_days"]; quorum=x["min_approvals"]
        if k in required or type(age) is not int or not 0<=age<=3660 or type(quorum) is not int or not 1<=quorum<=10: raise ValueError()
        required[k]=word(x["owner"]),word(x["digest"],r"[0-9a-f]{64}"),age,quorum
    if not isinstance(data["receipts"],list) or not isinstance(data["approvals"],list) or max(len(data["receipts"]),len(data["approvals"]))>20000: raise ValueError()
    for x in data["receipts"]:
        fields(x,"id deliverable digest observed")
        k=word(x["id"]); parent=word(x["deliverable"]); when=day(x["observed"])
        if k in receipts or parent not in required: raise ValueError()
        receipts[k]=(parent,when,word(x["digest"],r"[0-9a-f]{64}"))
        if when<=at: by[parent].append((when,k))
    aids=set()
    for x in data["approvals"]:
        fields(x,"id receipt reviewer reviewed decision")
        k=word(x["id"]); r=word(x["receipt"]); who=word(x["reviewer"]); when=day(x["reviewed"])
        if k in aids or r not in receipts or when<receipts[r][1] or x["decision"] not in ("approve","hold"): raise ValueError()
        aids.add(k)
        if when<=at:
            prior=votes[r].get(who)
            if prior is None or when>prior[0]: votes[r][who]=(when,x["decision"],k)
            elif when==prior[0]:
                if x["decision"]!=prior[1]: raise ValueError()
                votes[r][who]=min(prior,(when,x["decision"],k))
    out={}
    for k,(owner,digest,age,quorum) in sorted(required.items()):
        dated=by[k]; checks=[]; selected=None; available=[]
        if not dated: checks.append("missing-receipt")
        else:
            when=max(x[0] for x in dated); latest=sorted(x[1] for x in dated if x[0]==when)
            if len(latest)>1: checks.append("ambiguous-latest-receipt")
            else:
                selected=latest[0]; _,_,got=receipts[selected]
                if got!=digest: checks.append("wrong-digest")
                if (at-when).days>age: checks.append("stale-evidence")
                active={who:entry for who,entry in votes[selected].items() if who!=owner}
                if any(entry[1]=="hold" for entry in active.values()): checks.append("independent-hold")
                available=sorted(entry[2] for entry in active.values() if entry[1]=="approve")
                if len(available)<quorum: checks.append("approval-quorum-not-met")
        out[k]={"state":"review" if checks else "ready","blockers":checks,"selected_receipt":selected,
                "independent_approval_records":available,"required_approvals":quorum}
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
