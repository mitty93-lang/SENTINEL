# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Compare declared patch manifests with approved transition receipts."""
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

HEX=r"[0-9a-f]{64}"
def section(packet,key):
    rows=packet[key]
    if not isinstance(rows,list) or len(rows)>20000:
        raise ValueError("Invalid manifest row count")
    return rows
def state(d):
    if d is None:
        return None
    fields(d,"sha256 bytes")
    if type(d["bytes"]) is not int or not 0<=d["bytes"]<=2**53-1:
        raise ValueError("Invalid byte count")
    return word(d["sha256"],HEX),d["bytes"]
def manifest(packet,key):
    out={}
    for row in section(packet,key):
        fields(row,"id metadata")
        uid=word(row["id"])
        detail=state(row["metadata"])
        if uid in out or detail is None:
            raise ValueError("Duplicate manifest member or missing metadata")
        out[uid]=detail
    return out
def audit(packet):
    fields(packet,"schema prior_version next_version prior next approved")
    if type(packet["schema"]) is not int or packet["schema"]!=1:
        raise ValueError("Expected schema 1")
    prior_v=word(packet["prior_version"])
    next_v=word(packet["next_version"])
    if prior_v==next_v:
        raise ValueError("Expected two distinct version labels")
    a=manifest(packet,"prior"); b=manifest(packet,"next")
    if not a and not b:
        raise ValueError("Both manifests are empty")
    want={}; used=set(); sizes={}
    def validate_digest_size(details):
        if details is None:
            return
        digest,count=details
        if digest in sizes and sizes[digest]!=count:
            raise ValueError("Digest has inconsistent declared sizes")
        sizes[digest]=count
    for details in (*a.values(),*b.values()):
        validate_digest_size(details)
    for row in section(packet,"approved"):
        fields(row,"id from to receipt")
        k=word(row["id"]); rec=word(row["receipt"]); p=state(row["from"]); q=state(row["to"])
        if k in want or rec in used or p==q:
            raise ValueError("Duplicate approval or invalid identical transition")
        want[k]=(p,q,rec); used.add(rec)
        validate_digest_size(p); validate_digest_size(q)
    out=[]; counts=Counter()
    for k in sorted(a.keys()|b.keys()|want.keys()):
        left=a.get(k); right=b.get(k); permit=want.get(k)
        action="unchanged" if left==right else "added" if left is None else "removed" if right is None else "modified"
        receipt=None
        if action=="unchanged":
            status="approved-change-not-observed" if permit else "unchanged"
        elif permit is None:
            status="unapproved-change"
        elif permit[:2]!=(left,right):
            status="approval-does-not-match"
        else:
            status="approved-change"; receipt=permit[2]
        counts[status]+=1
        out.append(dict(id=k,action=action,status=status,approval_receipt=receipt))
    return {"prior_version":prior_v,"next_version":next_v,"counts":dict(counts),"members":out,
            "needs_review":sum(r["status"] not in ("unchanged","approved-change") for r in out)}

def main():
    p=argparse.ArgumentParser(description=__doc__,epilog=CREDIT)
    p.add_argument("manifests",type=Path); a=p.parse_args()
    print(CREDIT,file=sys.stderr)
    try:
        data,digest=read(a.manifests); result=audit(data)
    except (OSError,ValueError,RecursionError) as exc:
        print(f"Invalid manifest packet: {exc}",file=sys.stderr)
        return 2
    result["input_sha256"]=digest
    print(json.dumps(result,sort_keys=True,indent=2))
    return int(bool(result["needs_review"]))

if __name__=="__main__":
    sys.exit(main())
