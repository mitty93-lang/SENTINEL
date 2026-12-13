# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Reconcile benign sample-document inventory metadata."""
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

def audit(packet):
    fields(packet,"schema licenses records")
    if type(packet["schema"]) is not int or packet["schema"] != 1:
        raise ValueError("Expected schema 1")
    licenses,records=packet["licenses"],packet["records"]
    if not isinstance(licenses,list) or not 1<=len(licenses)<=512:
        raise ValueError("Expected 1–512 allowed license labels")
    allowed={word(x) for x in licenses}
    if len(allowed)!=len(licenses):
        raise ValueError("Duplicate allowed license label")
    if not isinstance(records,list) or not 1<=len(records)<=20000:
        raise ValueError("Expected 1–20000 records")
    groups=defaultdict(list)
    ids=set()
    for row in records:
        fields(row,"id sha256 size media partition source license approved")
        uid=word(row["id"])
        digest=word(row["sha256"],r"[0-9a-f]{64}")
        license_id=word(row["license"])
        source=word(row["source"])
        size=row["size"]
        if uid in ids or type(size) is not int or not 1<=size<=1073741824:
            raise ValueError("Duplicate ID or invalid size")
        if row["media"] not in ("text-plain","text-csv","application-json") or row["partition"] not in ("reference","practice","evaluation") or type(row["approved"]) is not bool:
            raise ValueError("Invalid media, partition or approval")
        ids.add(uid)
        groups[digest].append((uid,size,row["media"],row["partition"],source,license_id,row["approved"]))
    counts=Counter(); results=[]; unique_bytes=0
    for digest,group in sorted(groups.items()):
        group.sort()
        reasons=[]
        if any(not v[6] for v in group):
            reasons.append("approval-required")
        if any(v[5] not in allowed for v in group):
            reasons.append("license-not-allowed")
        for index,reason in ((1,"size-conflict"),(2,"media-conflict"),(3,"partition-conflict"),(5,"license-conflict")):
            if len({v[index] for v in group})>1:
                reasons.append(reason)
        status="held" if reasons else "ready"
        counts[status]+=1
        if not reasons:
            unique_bytes+=group[0][1]
        results.append({"sha256":digest,"status":status,"reasons":reasons,
                        "canonical_id":None if reasons else group[0][0],
                        "record_ids":[v[0] for v in group],"sources":sorted({v[4] for v in group})})
    return {"records":len(records),"groups":len(groups),"ready":counts["ready"],"held":counts["held"],
            "ready_unique_bytes":unique_bytes,"entries":results}
def main():
    p=argparse.ArgumentParser(description=__doc__,epilog=CREDIT)
    p.add_argument("register",type=Path)
    args=p.parse_args()
    print(CREDIT,file=sys.stderr)
    try:
        packet,digest=read(args.register)
        result=audit(packet)
    except (ValueError,OSError,RecursionError) as exc:
        print(f"Invalid register: {exc}",file=sys.stderr)
        return 2
    result["input_sha256"]=digest
    print(json.dumps(result,sort_keys=True,indent=2))
    return int(bool(result["held"]))
if __name__=="__main__":
    sys.exit(main())
