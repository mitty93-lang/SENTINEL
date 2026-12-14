# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Review approved public interface symbol metadata without opening binaries."""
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

PAT=r"[A-Za-z_][A-Za-z0-9_]{0,127}"
HEX=r"[0-9a-f]{64}"
def rows(data,key,limit):
    v=data[key]
    if not isinstance(v,list) or len(v)>limit:
        raise ValueError("Invalid metadata row count")
    return v
def exports(data,key):
    result={}
    for row in rows(data,key,20000):
        fields(row,"symbol platform kind signature_sha256")
        uid=word(row["platform"]),word(row["symbol"],PAT)
        if uid in result or row["kind"] not in ("function","data"):
            raise ValueError("Duplicate export or invalid symbol kind")
        result[uid]=(row["kind"],word(row["signature_sha256"],HEX))
    return result
def audit(data):
    fields(data,"schema as_of before after deprecations")
    if type(data["schema"]) is not int or data["schema"]!=1:
        raise ValueError("Expected schema 1")
    now=day(data["as_of"]); left=exports(data,"before"); right=exports(data,"after")
    if not left and not right:
        raise ValueError("At least one export required")
    permits={}; receipts=set()
    for x in rows(data,"deprecations",20000):
        fields(x,"platform symbol prior_signature receipt starts ends")
        k=word(x["platform"]),word(x["symbol"],PAT)
        signature=word(x["prior_signature"],HEX); receipt=word(x["receipt"])
        a,b=day(x["starts"]),day(x["ends"])
        if k not in left or k in permits or receipt in receipts or a>b:
            raise ValueError("Unknown deprecation target, duplicate or invalid interval")
        permits[k]=(signature,receipt,a,b); receipts.add(receipt)
    result=[]; counts=Counter()
    for k in sorted(left.keys()|right.keys()):
        before=left.get(k); after=right.get(k); vote=None; reasons=[]
        if before is None:
            status="added"
        elif after is None:
            p=permits.get(k)
            if p and p[0]==before[1] and p[2]<=now<=p[3]:
                status="approved-deprecation"; vote=p[1]
            else:
                status="removed"; reasons.append("no-current-exact-deprecation")
        elif before!=after:
            status="changed"
            if before[0]!=after[0]:
                reasons.append("kind-changed")
            if before[1]!=after[1]:
                reasons.append("signature-declaration-changed")
        else:
            status="stable"
        counts[status]+=1
        result.append(dict(platform=k[0],symbol=k[1],state=status,approval_receipt=vote,issues=reasons))
    return {"counts":dict(counts),"exports":result,"needs_review":sum(bool(r["issues"]) for r in result)}

def main():
    p=argparse.ArgumentParser(description=__doc__,epilog=CREDIT)
    p.add_argument("exports",type=Path); a=p.parse_args()
    print(CREDIT,file=sys.stderr)
    try:
        data,digest=read(a.exports); result=audit(data)
    except (OSError,ValueError,RecursionError) as exc:
        print(f"Invalid symbol manifest: {exc}",file=sys.stderr)
        return 2
    result["input_sha256"]=digest
    print(json.dumps(result,sort_keys=True,indent=2))
    return int(bool(result["needs_review"]))
if __name__=="__main__":
    sys.exit(main())
