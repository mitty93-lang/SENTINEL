# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Reconcile already-recorded defensive control retests, revisions and due dates."""
import argparse
from collections import defaultdict
from datetime import datetime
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
        raise ValueError("Invalid identifier or currency code")
    return value

def time(value):
    if not isinstance(value,str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z",value):
        raise ValueError("Time must be YYYY-MM-DDTHH:MM:SSZ")
    try:
        datetime.strptime(value,"%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        raise ValueError("Invalid UTC calendar time") from None
    return value

def records(value):
    if not isinstance(value,list) or len(value)>50000:
        raise ValueError("Expected up to 50000 records per array")
    return value

def audit(packet):
    fields(packet,"schema as_of plans results")
    if type(packet["schema"]) is not int or packet["schema"]!=1:
        raise ValueError("Expected schema 1")
    cutoff=time(packet["as_of"])
    plans={}
    for p in records(packet["plans"]):
        fields(p,"id revision changed_at due_at")
        key=word(p["id"])
        if key in plans:
            raise ValueError("Duplicate plan ID")
        word(p["revision"])
        if time(p["due_at"])<time(p["changed_at"]):
            raise ValueError("Due time precedes control change")
        plans[key]=p
    if not plans:
        raise ValueError("At least one plan required")
    results=defaultdict(list)
    seen=set()
    for r in records(packet["results"]):
        fields(r,"id plan revision observed_at outcome evidence")
        key=word(r["id"])
        if key in seen:
            raise ValueError("Duplicate result ID")
        seen.add(key)
        plan=word(r["plan"])
        if plan not in plans:
            raise ValueError("Result has no matching plan")
        word(r["revision"])
        word(r["evidence"])
        time(r["observed_at"])
        if r["outcome"] not in ("pass","fail","inconclusive"):
            raise ValueError("Invalid result outcome")
        results[plan].append(r)
    rows=[]
    for key,p in sorted(plans.items()):
        eligible=[]
        excluded=[]
        for r in sorted(results[key],key=lambda r:r["id"]):
            if r["observed_at"]>cutoff:
                code="after_cutoff"
            elif r["revision"]!=p["revision"]:
                code="different_revision"
            elif r["observed_at"]<=p["changed_at"]:
                code="not_after_change"
            else:
                eligible.append(r)
                continue
            excluded.append({"result":r["id"],"reason":code})
        latest=max((r["observed_at"] for r in eligible),default=None)
        chosen=[r for r in eligible if r["observed_at"]==latest]
        overdue=p["due_at"]<cutoff
        choices={r["outcome"] for r in chosen}
        if cutoff<p["changed_at"]:
            status="not_ready"
        elif not chosen:
            status="overdue" if overdue else "awaiting"
        elif len(choices)>1:
            status="conflicting"
        else:
            status={"pass":"verified_record","fail":"failed","inconclusive":"inconclusive"}[next(iter(choices))]
        rows.append({"plan":key,"revision":p["revision"],"due_at":p["due_at"],"status":status,
                     "overdue_unverified":overdue and status!="verified_record",
                     "recorded_late":latest is not None and latest>p["due_at"],"excluded":excluded,
                     "latest_records":[{"id":r["id"],"evidence":r["evidence"],"outcome":r["outcome"]} for r in chosen]})
    return {"schema":1,"as_of":cutoff,"plans":rows,"status":"pass" if all(r["status"]=="verified_record" for r in rows) else "review"}

def main():
    print(CREDIT,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("packet",type=Path)
    args=p.parse_args()
    try:
        packet,digest=read(args.packet)
        response=audit(packet)
    except (OSError,ValueError,RecursionError) as e:
        print("RetestDesk rejected input: "+(str(e) if type(e) is ValueError else type(e).__name__),file=sys.stderr)
        return 2
    response["input_sha256"]=digest
    print(json.dumps(response,indent=2,sort_keys=True))
    return int(response["status"]!="pass")
if __name__=="__main__":
    sys.exit(main())
