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
    fields(data,"schema as_of controls receipts exceptions")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError()
    at=day(data["as_of"]); controls={}; receipts=defaultdict(list); exc={}; seen=set()
    for x in collection(data["controls"]):
        fields(x,"id owner max_age"); k=word(x["id"]); age=x["max_age"]
        if k in controls or type(age) is not int or not 0<=age<=3660: raise ValueError()
        controls[k]=word(x["owner"]),age
    for key in ("receipts","exceptions"):
        if not isinstance(data[key],list) or len(data[key])>20000: raise ValueError()
    for x in data["receipts"]:
        fields(x,"id control date reviewer result"); i=word(x["id"]); k=word(x["control"]); dt=day(x["date"]); who=word(x["reviewer"])
        if k not in controls or i in seen or x["result"] not in ("accepted","rejected"): raise ValueError()
        seen.add(i)
        if dt<=at and who!=controls[k][0]: receipts[k].append((dt,i,x["result"]))
    for x in data["exceptions"]:
        fields(x,"id control start end reviewer"); i=word(x["id"]); k=word(x["control"]); a=day(x["start"]); b=day(x["end"]); who=word(x["reviewer"])
        if k not in controls or i in seen or k in exc or a>b or who==controls[k][0]: raise ValueError()
        seen.add(i); exc[k]=a,b,i
    out={}
    for k,(owner,age) in sorted(controls.items()):
        evidence=receipts[k]; recent=max((v[0] for v in evidence),default=None)
        newest=[v for v in evidence if v[0]==recent]; statuses={v[2] for v in newest}
        hold="rejected" in statuses; issued=exc.get(k); defer=issued and issued[0]<=at<=issued[1]
        due=None if recent is None else recent.fromordinal(min(date.max.toordinal(),recent.toordinal()+age)).isoformat()
        state="review" if hold else "ready" if recent is not None and (at-recent).days<=age else "ready" if defer else "review"
        reason="rejected-or-conflicting" if hold else "current" if recent is not None and (at-recent).days<=age else "deferred" if defer else "no-evidence" if recent is None else "expired-evidence"
        out[k]=dict(state=state,reason=reason,evidence_due=due,reviewer_receipts=sorted(v[1] for v in newest),
                    deferral_id=issued[2] if reason=="deferred" else None,deferral_end=issued[1].isoformat() if reason=="deferred" else None)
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
