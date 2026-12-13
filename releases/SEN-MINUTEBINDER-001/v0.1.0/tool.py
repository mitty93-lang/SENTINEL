# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Reconcile redacted tabletop documentary evidence and witnesses."""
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

def rows(x,key,limit,min_n):
    value=x[key]
    if not isinstance(value,list) or not min_n<=len(value)<=limit:
        raise ValueError(f"Invalid {key} row count")
    return value

def audit(packet):
    fields(packet,"schema starts closes cutoff required documents witnesses")
    if type(packet["schema"]) is not int or packet["schema"]!=1:
        raise ValueError("Expected schema 1")
    start,end,at=(day(packet[k]) for k in ("starts","closes","cutoff"))
    if not start<=end<=at:
        raise ValueError("Expected starts ≤ closes ≤ cutoff")
    req={}
    for r in rows(packet,"required",512,1):
        fields(r,"kind min_witnesses")
        k=word(r["kind"]); n=r["min_witnesses"]
        if k in req or type(n) is not int or not 1<=n<=20:
            raise ValueError("Duplicate required kind or invalid witness minimum")
        req[k]=n
    docs={}
    for r in rows(packet,"documents",20000,0):
        fields(r,"id kind recorded owner sha256")
        uid=word(r["id"]); k=word(r["kind"]); owner=word(r["owner"]); stamp=day(r["recorded"])
        digest=word(r["sha256"],r"[0-9a-f]{64}")
        if uid in docs or k not in req:
            raise ValueError("Duplicate document ID or unknown kind")
        docs[uid]=(k,stamp,owner,digest)
    witnesses=defaultdict(dict); seen=set()
    for r in rows(packet,"witnesses",30000,0):
        fields(r,"id document reviewer observed sha256 outcome")
        uid=word(r["id"]); doc=word(r["document"]); who=word(r["reviewer"]); stamp=day(r["observed"])
        digest=word(r["sha256"],r"[0-9a-f]{64}")
        if uid in seen or doc not in docs or r["outcome"] not in ("confirm","dispute"):
            raise ValueError("Duplicate witness ID or invalid linked witness")
        seen.add(uid)
        if stamp<docs[doc][1]:
            raise ValueError("Witness observation predates document record")
        if stamp>at:
            continue
        group=witnesses[doc].setdefault(who,[])
        group.append((stamp,uid,digest,r["outcome"]))
    output=[]; accepted=Counter(); total=Counter()
    for uid,(k,recorded,owner,digest) in sorted(docs.items()):
        total[k]+=1
        reasons=[]; verified=[]; conflicting=[]
        if not start<=recorded<=end:
            reasons.append("outside-exercise-window")
        for who,obs in sorted(witnesses[uid].items()):
            if who==owner:
                continue
            recent=max(x[0] for x in obs)
            versions=[x for x in obs if x[0]==recent]
            if any(x[2]!=digest or x[3]!="confirm" for x in versions):
                conflicting.extend(x[1] for x in versions if x[2]!=digest or x[3]!="confirm")
            else:
                verified.append(who)
        if conflicting:
            reasons.append("disputed-or-digest-mismatch")
        if len(verified)<req[k]:
            reasons.append("insufficient-independent-witnesses")
        if not reasons:
            accepted[k]+=1
        output.append(dict(id=uid,kind=k,in_window=start<=recorded<=end,
                           matching_independent_witnesses=len(verified),
                           contradictory_witness_records=sorted(conflicting),issues=reasons))
    statuses=[dict(kind=k,submitted=total[k],accepted=accepted[k],status="covered" if accepted[k] else "missing-qualified-evidence") for k in sorted(req)]
    return {"kinds":statuses,"documents":output,"missing_kinds":sum(s["status"]!="covered" for s in statuses),
            "documents_requiring_review":sum(bool(x["issues"]) for x in output)}

def main():
    p=argparse.ArgumentParser(description=__doc__,epilog=CREDIT)
    p.add_argument("evidence",type=Path); a=p.parse_args()
    print(CREDIT,file=sys.stderr)
    try:
        data,digest=read(a.evidence); out=audit(data)
    except (OSError,ValueError,RecursionError) as exc:
        print(f"Invalid evidence register: {exc}",file=sys.stderr)
        return 2
    out["input_sha256"]=digest
    print(json.dumps(out,sort_keys=True,indent=2))
    return int(bool(out["missing_kinds"] or out["documents_requiring_review"]))

if __name__=="__main__":
    sys.exit(main())
