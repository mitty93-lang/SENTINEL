# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Analyze declared control coverage from saved records."""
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

def collection(rows):
    if not isinstance(rows,list) or not 1<=len(rows)<=20000: raise ValueError()
    return rows

def audit(data):
    fields(data,"schema as_of candidates build_receipts review_receipts")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    today=day(data["as_of"])
    digest_rule=r"[0-9a-f]{64}"
    expected={}
    def facts(row):
        n=row["bytes"]
        if type(n) is not int or not 1<=n<=10**12: raise ValueError("Invalid declared size")
        return word(row["sha256"],digest_rule),n
    for c in collection(data["candidates"]):
        fields(c,"candidate artifact bytes sha256 release_owner prepared_on")
        k=word(c["candidate"]),word(c["artifact"])
        t=day(c["prepared_on"])
        if k in expected or t>today: raise ValueError("Invalid candidate")
        expected[k]=(facts(c),word(c["release_owner"]),t)
    def collect(rows):
        out={}
        for r in collection(rows):
            fields(r,"candidate artifact bytes sha256 reviewer observed_on")
            k=word(r["candidate"]),word(r["artifact"])
            d=day(r["observed_on"])
            if k not in expected or k in out or d>today: raise ValueError("Invalid receipt key or date")
            out[k]=(facts(r),word(r["reviewer"]),d)
        return out
    b,v=collect(data["build_receipts"]),collect(data["review_receipts"])
    out=defaultdict(dict)
    for k,(f,owner,t) in sorted(expected.items()):
        issues=[]
        br,vr=b.get(k),v.get(k)
        for name,r in (("build",br),("review",vr)):
            if r is None: issues.append(name+"_missing")
            else:
                if r[0][0]!=f[0]: issues.append(name+"_digest_mismatch")
                if r[0][1]!=f[1]: issues.append(name+"_size_mismatch")
                if r[2]<t: issues.append(name+"_predates_candidate")
        if vr and (vr[1]==owner or br and vr[1]==br[1]): issues.append("reviewer_not_independent")
        if vr and br and vr[2]<br[2]: issues.append("review_predates_build_receipt")
        out[k[0]][k[1]]={"issues":issues,"declared_bytes":f[1]}
    return {k:{"state":"review" if any(v["issues"] for v in rows.values()) else "ready","artifacts":rows} for k,rows in out.items()}

def main():
    parser=argparse.ArgumentParser(description="Compare administrative application access declarations with approved operation rules.")
    parser.add_argument("packet",type=Path); args=parser.parse_args()
    print(CREDIT,file=sys.stderr)
    try:
        data,digest=read(args.packet); rows=audit(data)
    except (OSError,ValueError,RecursionError):
        print("Invalid packet",file=sys.stderr); return 2
    n=sum(x["state"]!="ready" for x in rows.values())
    print(json.dumps(dict(rows=rows,input_sha256=digest,needs_review=n),sort_keys=True))
    return int(bool(n))
if __name__=="__main__": sys.exit(main())
