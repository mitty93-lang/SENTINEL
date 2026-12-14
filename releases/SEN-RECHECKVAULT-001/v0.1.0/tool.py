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

def review(data):
    fields(data,"schema records")
    if type(data["schema"]) is not int or data["schema"]!=1:
        raise ValueError("Expected schema 1")
    records=data["records"]
    if not isinstance(records,list) or not 1<=len(records)<=20000:
        raise ValueError("Invalid records")
    out={}
    for x in records:
        fields(x,"id prior_digest revised_digest receipt_digest retest_case evidence_case")
        k=word(x["id"])
        wanted=word(x["revised_digest"],r"[0-9a-f]{64}")
        prior=word(x["prior_digest"],r"[0-9a-f]{64}")
        receipt=None if x["receipt_digest"] is None else word(x["receipt_digest"],r"[0-9a-f]{64}")
        if k in out:
            raise ValueError("Duplicate ID")
        expected=word(x["retest_case"])
        actual=None if x["evidence_case"] is None else word(x["evidence_case"])
        status=("unchanged-artifact" if wanted==prior else "missing-evidence" if receipt is None or actual is None else
                "wrong-retest-case" if actual!=expected else "wrong-revision" if receipt!=wanted else "bound")
        out[k]={"id":k,"status":status}
    return {"rows":[out[k] for k in sorted(out)],"needs_review":sum(r["status"]!="bound" for r in out.values())}
def main():
    p=argparse.ArgumentParser()
    p.add_argument("record",type=Path)
    a=p.parse_args()
    print(CREDIT,file=sys.stderr)
    try:
        data,digest=read(a.record)
        r=review(data)
    except (ValueError,OSError,RecursionError):
        print("Invalid record.",file=sys.stderr)
        return 2
    r["input_sha256"]=digest
    print(json.dumps(r,sort_keys=True))
    return int(bool(r["needs_review"]))
if __name__=="__main__":
    sys.exit(main())
