# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Compare saved decisions from approved clerical policy examples."""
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

DECISIONS=("retain","archive","manual-review")
def subset(packet,key,limit,minimum):
    v=packet[key]
    if not isinstance(v,list) or not minimum<=len(v)<=limit:
        raise ValueError(f"Invalid {key} row count")
    return v
def decision(v):
    if v not in DECISIONS:
        raise ValueError("Unknown disposition")
    return v
def ledger(packet,label,keys):
    rows={}
    for r in subset(packet,label,20000,0):
        fields(r,"case decision record")
        uid=word(r["case"]); rec=word(r["record"]); d=decision(r["decision"])
        if uid not in keys or uid in rows:
            raise ValueError("Unknown or duplicate case decision")
        rows[uid]=(d,rec)
    return rows

def audit(packet):
    fields(packet,"schema on cases baseline candidate approvals")
    if type(packet["schema"]) is not int or packet["schema"]!=1:
        raise ValueError("Expected schema 1")
    at=day(packet["on"]); keys={}
    for r in subset(packet,"cases",20000,1):
        fields(r,"id category")
        k=word(r["id"]); category=word(r["category"])
        if k in keys:
            raise ValueError("Duplicate case ID")
        keys[k]=category
    before=ledger(packet,"baseline",keys); after=ledger(packet,"candidate",keys)
    approvals={}; refs=set()
    for x in subset(packet,"approvals",20000,0):
        fields(x,"case from to starts ends receipt")
        uid=word(x["case"]); old=decision(x["from"]); new=decision(x["to"])
        start,end=day(x["starts"]),day(x["ends"]); rec=word(x["receipt"])
        if uid not in keys or uid in approvals or rec in refs or old==new or start>end:
            raise ValueError("Unknown case, duplicate receipt or invalid transition")
        approvals[uid]=(old,new,start,end,rec); refs.add(rec)
    out=[]; counts=Counter()
    for uid in sorted(keys):
        a,b=(before.get(uid),after.get(uid)); app=approvals.get(uid); receipt=None
        if a is None and b is None:
            state="no-evidence"
        elif a is None:
            state="no-baseline"
        elif b is None:
            state="no-candidate"
        elif a[0]==b[0]:
            state="unchanged"
        elif app and app[:2]==(a[0],b[0]) and app[2]<=at<=app[3]:
            state="approved-change"; receipt=app[4]
        else:
            state="unapproved-change"
        counts[state]+=1
        out.append(dict(case=uid,category=keys[uid],state=state,
                        baseline=None if a is None else a[0],baseline_record=None if a is None else a[1],
                        candidate=None if b is None else b[0],candidate_record=None if b is None else b[1],
                        approval_receipt=receipt))
    return {"decisions":out,"counts":dict(counts),"needs_review":sum(x["state"] not in ("unchanged","approved-change") for x in out)}

def main():
    p=argparse.ArgumentParser(description=__doc__,epilog=CREDIT)
    p.add_argument("decisions",type=Path); a=p.parse_args()
    print(CREDIT,file=sys.stderr)
    try:
        data,digest=read(a.decisions); out=audit(data)
    except (OSError,ValueError,RecursionError) as exc:
        print(f"Invalid decision packet: {exc}",file=sys.stderr)
        return 2
    out["input_sha256"]=digest
    print(json.dumps(out,sort_keys=True,indent=2))
    return int(bool(out["needs_review"]))

if __name__=="__main__":
    sys.exit(main())
