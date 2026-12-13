# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Reconcile redacted report intake queue metadata."""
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

from datetime import timedelta

def rows(packet,key,limit):
    value=packet[key]
    if not isinstance(value,list) or not 1<=len(value)<=limit:
        raise ValueError(f"Expected 1–{limit} {key}")
    return value

def audit(packet):
    fields(packet,"schema as_of channels cases")
    if type(packet["schema"]) is not int or packet["schema"]!=1:
        raise ValueError("Expected schema 1")
    cutoff=day(packet["as_of"])
    policy={}
    for x in rows(packet,"channels",512):
        fields(x,"id team acknowledgement_days")
        k=word(x["id"]); team=word(x["team"]); days=x["acknowledgement_days"]
        if k in policy or type(days) is not int or not 0<=days<=365:
            raise ValueError("Duplicate channel or invalid acknowledgement days")
        policy[k]=(team,days)
    seen=set(); out=[]; counts=Counter()
    for row in rows(packet,"cases",20000):
        fields(row,"id channel received acknowledged team")
        uid=word(row["id"]); channel=word(row["channel"])
        if uid in seen:
            raise ValueError("Duplicate case ID")
        seen.add(uid)
        entered=day(row["received"])
        ack=None if row["acknowledged"] is None else day(row["acknowledged"])
        owner=None if row["team"] is None else word(row["team"])
        if ack is not None and ack<entered:
            raise ValueError("Acknowledgement predates receipt")
        if entered>cutoff:
            counts["future_receipt"]+=1
            continue
        issues=[]
        q=policy.get(channel)
        due=None
        if q is None:
            status="unmapped"
            issues.append("unmapped-channel")
        else:
            team,days=q
            due=entered+timedelta(days=days)
            if owner is None:
                issues.append("unassigned")
            elif owner!=team:
                issues.append("routing-mismatch")
            if ack is None or ack>cutoff:
                status="overdue" if cutoff>due else "open"
            else:
                status="acknowledged-late" if ack>due else "acknowledged-on-time"
            if status in ("overdue","acknowledged-late"):
                issues.append(status)
        counts[status]+=1
        out.append(dict(id=uid,channel=channel,assigned_team=owner,
                        expected_team=q[0] if q else None,
                        due=due.isoformat() if due is not None else None,
                        status=status,issues=issues))
    return dict(as_of=cutoff.isoformat(),reviewed=len(out),future_receipts=counts.pop("future_receipt",0),
                cases=sorted(out,key=lambda x:x["id"]),counts=dict(counts),
                action_required=sum(bool(x["issues"]) for x in out))

def main():
    p=argparse.ArgumentParser(description=__doc__,epilog=CREDIT); p.add_argument("register",type=Path)
    a=p.parse_args()
    print(CREDIT,file=sys.stderr)
    try:
        obj,digest=read(a.register)
        r=audit(obj)
    except (ValueError,OSError,OverflowError,RecursionError) as err:
        print(f"Invalid register: {err}",file=sys.stderr)
        return 2
    r["input_sha256"]=digest
    print(json.dumps(r,sort_keys=True,indent=2))
    return int(bool(r["action_required"]))

if __name__=="__main__":
    sys.exit(main())
