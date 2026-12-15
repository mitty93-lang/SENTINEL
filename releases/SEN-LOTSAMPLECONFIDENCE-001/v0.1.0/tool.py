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
    from math import comb
    from fractions import Fraction
    fields(data,"schema lots")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    def integer(x,lo,hi):
        if type(x) is not int or not lo<=x<=hi: raise ValueError("Invalid sampling parameters")
        return x
    out={}
    lots=collection(data["lots"])
    if len(lots)>64: raise ValueError("Too many lots")
    for row in lots:
        fields(row,"id size assumed_defective sample_size required_detection_basis_points")
        k=word(row["id"]); size=integer(row["size"],1,10000)
        bad=integer(row["assumed_defective"],1,size)
        sample=integer(row["sample_size"],0,size)
        target=integer(row["required_detection_basis_points"],1,10000)
        if k in out: raise ValueError("Duplicate lot")
        def probability(n):
            if n>size-bad: return Fraction(1)
            return 1-Fraction(comb(size-bad,n),comb(size,n))
        exact=probability(sample); bound=Fraction(target,10000)
        lo,hi=0,size-bad+1
        while lo<hi:
            mid=(lo+hi)//2
            if probability(mid)<bound: lo=mid+1
            else: hi=mid
        meets=exact>=bound
        out[k]={"state":"ready" if meets else "review","issues":[] if meets else ["sample_below_target"],
                "detect_at_least_one_exact":str(exact),"smallest_sample_for_target":lo}
    return out

def main():
    parser=argparse.ArgumentParser(description="LotSampleConfidence: offline evidence review.")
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
