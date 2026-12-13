# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Review saved approval receipts for benign clerical agent actions."""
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
        raise ValueError("Invalid identifier")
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

CAPABILITIES=("format-report","summarize-worksheet","compute-totals")
def identity(row):
    if row["capability"] not in CAPABILITIES:
        raise ValueError("Unsupported capability")
    return word(row["agent"]),word(row["task"]),row["capability"]
def reconcile(m):
    fields(m,"schema cutoff grants events")
    if type(m["schema"]) is not int or m["schema"]!=1:
        raise ValueError("Expected schema 1")
    cutoff=time(m["cutoff"])
    grants={}
    for r in records(m["grants"]):
        fields(r,"id agent task capability issued expires revoked single_use")
        uid=word(r["id"])
        start,end=time(r["issued"]),time(r["expires"])
        stop=time(r["revoked"]) if r["revoked"] is not None else None
        if uid in grants or end<=start or (stop is not None and stop<start) or type(r["single_use"]) is not bool:
            raise ValueError("Repeated grant or invalid lifetime/usage")
        grants[uid]=(identity(r),start,end,stop,r["single_use"])
    seen=set()
    matched=defaultdict(list)
    output=[]
    for r in records(m["events"]):
        fields(r,"id agent task capability at grant")
        uid,gid=word(r["id"]),word(r["grant"])
        at=time(r["at"])
        k=identity(r)
        if uid in seen or at>cutoff:
            raise ValueError("Repeated event or event after cutoff")
        seen.add(uid)
        findings=[]
        if gid not in grants:
            findings.append("receipt_missing")
        else:
            allowed,start,end,stop,single=grants[gid]
            if k!=allowed:
                findings.append("scope_mismatch")
            if at<start or at>=end:
                findings.append("outside_validity")
            if stop is not None and at>=stop:
                findings.append("receipt_revoked")
            if single and not findings:
                matched[gid].append(findings)
        output.append({"event":uid,"receipt":gid,"findings":findings})
    if not output:
        raise ValueError("Expected at least one recorded event")
    for uses in matched.values():
        if len(uses)>1:
            for f in uses:
                f.append("single_use_consumed_multiple_times")
    return {"schema":1,"status":"review" if any(r["findings"] for r in output) else "match",
            "events":sorted(output,key=lambda r:r["event"])}
def main():
    print(CREDIT,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("packet",type=Path)
    args=p.parse_args()
    try:
        m,digest=read(args.packet)
        result=reconcile(m)
    except (OSError,ValueError,RecursionError) as e:
        print("GrantReceipt rejected input: "+(str(e) if type(e) is ValueError else type(e).__name__),file=sys.stderr)
        return 2
    result["input_sha256"]=digest
    print(json.dumps(result,indent=2,sort_keys=True))
    return int(result["status"]=="review")
if __name__=="__main__":
    sys.exit(main())
