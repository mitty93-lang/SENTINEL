# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Reconcile declared firmware metadata against compatibility baselines."""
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

def list_of(data,key,limit):
    rows=data[key]
    if not isinstance(rows,list) or not 1<=len(rows)<=limit:
        raise ValueError(f"Expected 1–{limit} {key}")
    return rows

def key(row):
    return word(row["board"]),word(row["revision"]),word(row["channel"])

def semantic_version(v):
    v=word(v,r"(?:0|[1-9][0-9]{0,5})(?:\.(?:0|[1-9][0-9]{0,5})){2}")
    return tuple(int(x) for x in v.split("."))

def audit(data):
    fields(data,"schema on policy metadata")
    if type(data["schema"]) is not int or data["schema"]!=1:
        raise ValueError("Expected schema 1")
    as_of=day(data["on"]); baseline={}
    for row in list_of(data,"policy",3000):
        fields(row,"board revision channel minimum maximum sha256 support_until")
        k=key(row)
        lo,hi=semantic_version(row["minimum"]),semantic_version(row["maximum"])
        digest=word(row["sha256"],r"[0-9a-f]{64}")
        if k in baseline or lo>hi:
            raise ValueError("Duplicate compatibility rule or reversed version range")
        baseline[k]=lo,hi,digest,day(row["support_until"])
    seen=set(); counts=Counter(); out=[]
    for row in list_of(data,"metadata",20000):
        fields(row,"id board revision channel version sha256 issued")
        uid=word(row["id"]); k=key(row)
        v=semantic_version(row["version"]); issued=day(row["issued"])
        digest=word(row["sha256"],r"[0-9a-f]{64}")
        if uid in seen:
            raise ValueError("Duplicate metadata ID")
        seen.add(uid)
        issues=[]
        if issued>as_of:
            issues.append("release-after-snapshot")
        rule=baseline.get(k)
        if rule is None:
            issues.append("unknown-compatibility")
        else:
            lo,hi,pin,until=rule
            if not lo<=v<=hi:
                issues.append("version-outside-range")
            if digest!=pin:
                issues.append("digest-mismatch")
            if as_of>until:
                issues.append("support-window-ended")
        counts.update(issues)
        out.append(dict(id=uid,board=k[0],revision=k[1],channel=k[2],version=row["version"],
                        status="review" if issues else "matches-baseline",issues=issues))
    return {"as_of":as_of.isoformat(),"review":sum(bool(x["issues"]) for x in out),
            "review_reasons":dict(counts),"records":sorted(out,key=lambda x:x["id"])}

def main():
    p=argparse.ArgumentParser(description=__doc__,epilog=CREDIT); p.add_argument("metadata",type=Path); a=p.parse_args()
    print(CREDIT,file=sys.stderr)
    try:
        data,digest=read(a.metadata); result=audit(data)
    except (ValueError,OSError,RecursionError) as exc:
        print(f"Invalid metadata: {exc}",file=sys.stderr)
        return 2
    result["input_sha256"]=digest
    print(json.dumps(result,sort_keys=True,indent=2))
    return int(bool(result["review"]))

if __name__=="__main__":
    sys.exit(main())
