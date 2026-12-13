# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Validate benign administrative document-review plans against scope approvals."""
import argparse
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

KINDS=("policy-review","backup-record-review","training-record-review")
LEVELS=("public","internal","restricted")
def days(value):
    if type(value) is not int or not 0<=value<=3660:
        raise ValueError("Expected 0 to 3660 retention days")
    return value
def rows(x):
    if not isinstance(x,list) or len(x)>10000:
        raise ValueError("Expected up to 10000 records")
    return x
def identity(r):
    if r["work"] not in KINDS or r["classification"] not in LEVELS:
        raise ValueError("Only permitted administrative record types may be reviewed")
    return word(r["bundle"]),r["work"],r["classification"]
def audit(p):
    fields(p,"schema approved proposed")
    if type(p["schema"]) is not int or p["schema"]!=1:
        raise ValueError("Expected schema 1")
    policy={}
    for x in rows(p["approved"]):
        fields(x,"id bundle work classification starts ends max_keep_days status")
        key=word(x["id"])
        a,b=day(x["starts"]),day(x["ends"])
        if key in policy or a>b or x["status"] not in ("allowed","withdrawn"):
            raise ValueError("Repeated or invalid approved scope")
        policy[key]=(identity(x),a,b,days(x["max_keep_days"]),x["status"])
    output=[]
    used=set()
    for q in rows(p["proposed"]):
        fields(q,"id approval bundle work classification starts ends keep_days")
        key,gid=word(q["id"]),word(q["approval"])
        a,b=day(q["starts"]),day(q["ends"])
        k,retention=identity(q),days(q["keep_days"])
        if key in used or a>b:
            raise ValueError("Repeated proposed task or invalid date range")
        used.add(key)
        record=policy.get(gid)
        flags=[]
        if record is None:
            flags.append("missing_scope_approval")
        else:
            allowed,start,finish,maximum,status=record
            if status!="allowed":
                flags.append("scope_withdrawn")
            if allowed!=k:
                flags.append("bundle_work_or_classification_mismatch")
            if not start<=a<=b<=finish:
                flags.append("outside_review_window")
            if retention>maximum:
                flags.append("retention_above_approval")
        output.append({"task":key,"approval":gid,"findings":flags})
    if not output:
        raise ValueError("Expected at least one proposed task")
    return {"schema":1,"status":"review" if any(x["findings"] for x in output) else "match",
            "tasks":sorted(output,key=lambda x:x["task"])}
def main():
    print(CREDIT,file=sys.stderr)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("packet",type=Path)
    args=cli.parse_args()
    try:
        p,digest=read(args.packet)
        result=audit(p)
    except (OSError,ValueError,RecursionError) as e:
        print("ScopeSlate input rejected: "+(str(e) if type(e) is ValueError else type(e).__name__),file=sys.stderr)
        return 2
    result["input_sha256"]=digest
    print(json.dumps(result,indent=2,sort_keys=True))
    return int(result["status"]=="review")
if __name__=="__main__":
    sys.exit(main())
