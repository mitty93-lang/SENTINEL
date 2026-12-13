# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Review redacted defensive control-finding workflow history."""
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

def items(x,key,n,minimum):
    v=x[key]
    if not isinstance(v,list) or not minimum<=len(v)<=n:
        raise ValueError(f"Invalid {key} record count")
    return v

def audit(data):
    fields(data,"schema as_of findings events")
    if type(data["schema"]) is not int or data["schema"]!=1:
        raise ValueError("Expected schema 1")
    cutoff=day(data["as_of"]); base={}
    for row in items(data,"findings",20000,1):
        fields(row,"id created owner")
        uid=word(row["id"]); created=day(row["created"]); owner=word(row["owner"])
        if uid in base:
            raise ValueError("Duplicate finding ID")
        base[uid]=(created,owner)
    event_ids=set(); events=defaultdict(list); orders=set()
    kinds=("transfer","ready","approve","close","reopen")
    for row in items(data,"events",40000,0):
        fields(row,"id finding date seq kind actor new_owner")
        eid=word(row["id"]); uid=word(row["finding"]); date_at=day(row["date"])
        seq=row["seq"]; kind=row["kind"]; actor=word(row["actor"])
        next_owner=None if row["new_owner"] is None else word(row["new_owner"])
        if uid not in base or eid in event_ids or type(seq) is not int or not 1<=seq<=1000000000:
            raise ValueError("Unknown finding, duplicate event ID or invalid sequence")
        if kind not in kinds or (kind=="transfer")!=(next_owner is not None):
            raise ValueError("Invalid event kind or owner field")
        if date_at<base[uid][0] or (uid,date_at,seq) in orders:
            raise ValueError("Event before finding or duplicate date and sequence")
        orders.add((uid,date_at,seq)); event_ids.add(eid)
        if date_at<=cutoff:
            events[uid].append((date_at,seq,eid,kind,actor,next_owner))
    report=[]; count=Counter()
    for uid,(started,owner) in sorted(base.items()):
        if started>cutoff:
            count["future"]+=1
            continue
        state="open"; problems=[]; approval=None
        for _,_,eid,kind,actor,next_owner in sorted(events[uid]):
            error=None
            if kind=="transfer":
                if state=="closed" or actor!=owner or owner==next_owner:
                    error="invalid-transfer"
                else:
                    owner=next_owner; state="open"; approval=None
            elif kind=="ready":
                if state!="open" or actor!=owner:
                    error="invalid-ready"
                else:
                    state="ready"
            elif kind=="approve":
                if state!="ready" or actor==owner:
                    error="non-independent-or-premature-approval"
                else:
                    state="approved"; approval=eid
            elif kind=="close":
                if state!="approved" or actor!=owner:
                    error="invalid-close"
                else:
                    state="closed"
            elif kind=="reopen":
                if state!="closed" or actor!=owner:
                    error="invalid-reopen"
                else:
                    state="open"; approval=None
            if error:
                problems.append(dict(event=eid,issue=error))
        count[state]+=1
        report.append(dict(id=uid,owner=owner,state=state,approval_event=approval,issues=problems))
    return {"as_of":cutoff.isoformat(),"findings":report,"counts":dict(count),
            "needs_review":sum(bool(x["issues"]) for x in report)}

def main():
    p=argparse.ArgumentParser(description=__doc__,epilog=CREDIT); p.add_argument("records",type=Path); a=p.parse_args()
    print(CREDIT,file=sys.stderr)
    try:
        data,digest=read(a.records); result=audit(data)
    except (ValueError,OSError,RecursionError) as exc:
        print(f"Invalid finding records: {exc}",file=sys.stderr)
        return 2
    result["input_sha256"]=digest
    print(json.dumps(result,sort_keys=True,indent=2))
    return int(bool(result["needs_review"]))

if __name__=="__main__":
    sys.exit(main())
