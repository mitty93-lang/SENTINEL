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

def audit(p):
    fields(p,"schema baseline imports")
    if type(p["schema"]) is not int or p["schema"]!=1: raise ValueError()
    groups=[]
    for name in ("baseline","imports"):
        rows=p[name]
        if not isinstance(rows,list) or not 1<=len(rows)<=20000: raise ValueError()
        d={}
        for r in rows:
            fields(r,"id fingerprint")
            k=word(r["id"]); v=word(r["fingerprint"],r"[0-9a-f]{64}")
            if k in d: raise ValueError()
            d[k]=v
        groups.append(d)
    a,b=groups
    return [{"id":k,"status":"new-in-export" if k not in a else "unseen-in-export" if k not in b else "identity-conflict" if a[k]!=b[k] else "matched"} for k in sorted(a.keys()|b.keys())]

def main():
    p=argparse.ArgumentParser(description="Reconcile opaque inventory handles across approved static exports.")
    p.add_argument("packet",type=Path)
    print(CREDIT,file=sys.stderr)
    try:
        data,digest=read(p.parse_args().packet); rows=audit(data)
    except (ValueError,OSError,RecursionError):
        print("Invalid packet",file=sys.stderr)
        return 2
    pending=sum(r["status"]!="matched" for r in rows)
    print(json.dumps(dict(rows=rows,input_sha256=digest,needs_review=pending),sort_keys=True))
    return int(bool(pending))
if __name__=="__main__": sys.exit(main())
