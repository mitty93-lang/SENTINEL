# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Reconcile abstract service ownership and retirement records."""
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

def rows(o,key,max_n,required):
    v=o[key]
    if not isinstance(v,list) or not required<=len(v)<=max_n:
        raise ValueError(f"Invalid {key} row count")
    return v

def audit(data):
    fields(data,"schema on refresh_days inventory attestations")
    if type(data["schema"]) is not int or data["schema"]!=1:
        raise ValueError("Expected schema 1")
    cutoff=day(data["on"]); age=data["refresh_days"]
    if type(age) is not int or not 0<=age<=3660:
        raise ValueError("Invalid refresh period")
    inventory={}
    for x in rows(data,"inventory",20000,1):
        fields(x,"id owner registered retired")
        uid=word(x["id"]); owner=word(x["owner"])
        registered=day(x["registered"]); retired=None if x["retired"] is None else day(x["retired"])
        if uid in inventory or (retired is not None and retired<registered):
            raise ValueError("Duplicate service ID or invalid retirement date")
        inventory[uid]=(owner,registered,retired)
    attest=defaultdict(list); seen=set()
    for x in rows(data,"attestations",20000,0):
        fields(x,"id service_id reviewer date disposition")
        eid=word(x["id"]); uid=word(x["service_id"]); signer=word(x["reviewer"]); date_at=day(x["date"])
        disp=x["disposition"]
        if eid in seen or disp not in ("active","retired") or uid not in inventory:
            raise ValueError("Duplicate or invalid attestation, or unknown service ID")
        if date_at<inventory[uid][1]:
            raise ValueError("Attestation predates registration")
        seen.add(eid); attest[uid].append((date_at,eid,signer,disp))
    counts=Counter(); output=[]
    for uid,(owner,reg,ret) in sorted(inventory.items()):
        if reg>cutoff:
            counts["not-yet-registered"]+=1
            continue
        expected="retired" if ret is not None and ret<=cutoff else "active"
        matching=[v for v in attest[uid] if v[0]<=cutoff and v[2]==owner]
        issues=[]
        receipts=[]
        if not matching:
            issues.append("no-owner-attestation")
        else:
            recent=max(v[0] for v in matching); latest=[v for v in matching if v[0]==recent]
            receipts=sorted(v[1] for v in latest)
            states={v[3] for v in latest}
            if len(states)>1:
                issues.append("contradictory-attestations")
            elif expected not in states:
                issues.append("state-mismatch")
            if expected=="retired" and recent<ret:
                issues.append("attestation-before-retirement")
            if expected=="active" and (cutoff-recent).days>age:
                issues.append("stale-active-attestation")
        state="needs-review" if issues else "confirmed-"+expected
        counts[state]+=1
        output.append(dict(id=uid,owner=owner,expected=expected,state=state,issues=issues,evidence_ids=receipts))
    return {"on":cutoff.isoformat(),"counts":dict(counts),"records":output,"needs_review":counts["needs-review"]}

def main():
    p=argparse.ArgumentParser(description=__doc__,epilog=CREDIT); p.add_argument("register",type=Path); a=p.parse_args()
    print(CREDIT,file=sys.stderr)
    try:
        data,digest=read(a.register); result=audit(data)
    except (ValueError,OSError,RecursionError) as exc:
        print(f"Invalid register: {exc}",file=sys.stderr)
        return 2
    result["input_sha256"]=digest
    print(json.dumps(result,sort_keys=True,indent=2))
    return int(bool(result["needs_review"]))

if __name__=="__main__":
    sys.exit(main())
