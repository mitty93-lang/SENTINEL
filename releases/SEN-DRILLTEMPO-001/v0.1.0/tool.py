# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Score fictional recovery-drill milestones against a predeclared rubric."""
import argparse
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

def bounded(x,low,high):
    if type(x) is not int or not low<=x<=high:
        raise ValueError("Invalid bounded integer")
    return x
def rows(x,cap):
    if not isinstance(x,list) or len(x)>cap:
        raise ValueError("Invalid row list")
    return x
def evaluate(p):
    fields(p,"schema as_of_seconds milestones observations")
    bounded(p["schema"],1,1)
    as_of=bounded(p["as_of_seconds"],0,604800)
    milestones={}
    for r in rows(p["milestones"],2000):
        fields(r,"id due_seconds points required")
        uid=word(r["id"])
        if uid in milestones or type(r["required"]) is not bool:
            raise ValueError("Repeated milestone or invalid required value")
        policy=bounded(r["due_seconds"],0,604800),bounded(r["points"],1,10000),r["required"]
        milestones[uid]=policy
    if not milestones:
        raise ValueError("No milestones declared")
    observations={}
    for r in rows(p["observations"],2000):
        fields(r,"milestone elapsed_seconds outcome receipt")
        uid=word(r["milestone"])
        if uid not in milestones or uid in observations or r["outcome"] not in ("demonstrated","failed","unverified"):
            raise ValueError("Repeated, undeclared or invalid observation")
        elapsed=bounded(r["elapsed_seconds"],0,604800)
        observations[uid]=elapsed,r["outcome"],word(r["receipt"])
    out=[]
    for uid,(due,points,required) in sorted(milestones.items()):
        record=observations.get(uid)
        receipt=None
        elapsed=None
        if record is None or record[0]>as_of:
            status="not_due" if as_of<due else "missing"
        else:
            elapsed,result,receipt=record
            status=("on_time" if elapsed<=due else "late") if result=="demonstrated" else result
        award=points if status=="on_time" else 0
        out.append({"milestone":uid,"status":status,"required":required,
                    "max_points":points,"awarded_points":award,"elapsed_seconds":elapsed,"receipt":receipt})
    pending=any(r["status"]=="not_due" for r in out)
    required_not_met=any(r["required"] and r["status"] not in ("on_time","not_due") for r in out)
    maximum=sum(r["max_points"] for r in out)
    total=sum(r["awarded_points"] for r in out)
    return {"schema":1,"scores":{"awarded_points":total,"possible_points":maximum},
            "status":"required_not_met" if required_not_met else "in_progress" if pending else "scored",
            "milestones":out}
def main():
    print(CREDIT,file=sys.stderr)
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("packet",type=Path)
    args=parser.parse_args()
    try:
        data,digest=read(args.packet)
        result=evaluate(data)
    except (OSError,ValueError,RecursionError) as e:
        print("DrillTempo input rejected: "+(str(e) if type(e) is ValueError else type(e).__name__),file=sys.stderr)
        return 2
    result["input_sha256"]=digest
    print(json.dumps(result,indent=2,sort_keys=True))
    return int(result["status"]=="required_not_met")
if __name__=="__main__":
    sys.exit(main())
