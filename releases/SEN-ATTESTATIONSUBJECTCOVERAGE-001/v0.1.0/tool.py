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
    fields(data,"artifacts statements")
    def digest(x): return word(x,r"[a-f0-9]{64}")
    def predicate(x): return word(x,r"https://[A-Za-z0-9./_:-]{1,240}")
    declared={}
    for a in collection(data["artifacts"]):
        fields(a,"artifact sha256 required_predicates")
        k=word(a["artifact"],r"[A-Za-z0-9_.-]{1,128}")
        need=[predicate(v) for v in collection(a["required_predicates"])]
        if k in declared or len(need)!=len(set(need)): raise ValueError("Duplicate artifact or predicate")
        declared[k]=(digest(a["sha256"]),set(need))
    matching=defaultdict(set); conflicting=defaultdict(set); count=0
    for s in collection(data["statements"]):
        fields(s,"_type predicateType subject predicate")
        if s["_type"]!="https://in-toto.io/Statement/v1" or not isinstance(s["predicate"],dict): raise ValueError("Unsupported Statement envelope")
        p=predicate(s["predicateType"])
        subjects=collection(s["subject"]); count+=len(subjects)
        if count>20000: raise ValueError("Too many subjects")
        seen=set()
        for r in subjects:
            fields(r,"name digest")
            k=word(r["name"],r"[A-Za-z0-9_.-]{1,128}")
            fields(r["digest"],"sha256")
            v=digest(r["digest"]["sha256"])
            if k in seen: raise ValueError("Duplicate subject name within statement")
            seen.add(k)
            if k in declared and p in declared[k][1]:
                (matching if v==declared[k][0] else conflicting)[k].add(p)
    out={}
    for k,(_,need) in declared.items():
        missing=sorted(need-matching[k]); wrong=sorted(conflicting[k])
        out[k]={"state":"review" if missing or wrong else "ready","missing_required_predicates":missing,"conflicting_predicates":wrong}
    return out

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
