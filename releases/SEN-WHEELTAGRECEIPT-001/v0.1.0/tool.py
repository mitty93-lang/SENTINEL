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
    from itertools import product
    fields(data,"schema releases")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    atom=r"[a-z0-9_]+"
    matrix=r"[a-z0-9_]+(?:\.[a-z0-9_]+)*"
    out={}
    for r in collection(data["releases"]):
        fields(r,"id distribution version required_tags files")
        k=word(r["id"])
        if k in out: raise ValueError("Duplicate release")
        dist=word(r["distribution"],r"[a-z0-9][a-z0-9_]{0,63}")
        version=word(r["version"],r"[a-z0-9][a-z0-9_.+!]{0,63}")
        expected=set()
        for tag in collection(r["required_tags"]):
            x=word(tag,rf"{atom}-{atom}-{atom}")
            if x in expected: raise ValueError("Duplicate required tag")
            expected.add(x)
        files=r["files"]
        if not isinstance(files,list) or len(files)>4000: raise ValueError("Invalid wheel inventory")
        names=set(); observed=set(); release_mismatch=0
        for name in files:
            word(name,r"[A-Za-z0-9_.+!-]+\.whl")
            if len(name)>255 or name in names: raise ValueError("Invalid or duplicate wheel file")
            names.add(name)
            parts=name[:-4].split("-")
            if len(parts) not in (5,6): raise ValueError("Invalid wheel filename")
            first,ver=parts[:2]
            word(first,r"[a-z0-9][a-z0-9_]{0,63}"); word(ver,r"[a-z0-9][a-z0-9_.+!]{0,63}")
            if len(parts)==6: word(parts[2],r"[0-9][A-Za-z0-9_]*")
            groups=[word(x,matrix).split(".") for x in parts[-3:]]
            combinations=1
            for values in groups: combinations*=len(values)
            if combinations>1024: raise ValueError("Too many compressed tag combinations")
            if (first,ver)!=(dist,version):
                release_mismatch+=1; continue
            observed.update("-".join(x) for x in product(*groups))
            if len(observed)>30000: raise ValueError("Too many observed tags")
        missing=len(expected-observed); unexpected=len(observed-expected)
        out[k]={"state":"review" if missing or unexpected or release_mismatch else "ready",
                "missing_tags":missing,"unexpected_tags":unexpected,"wrong_release_files":release_mismatch}
    return out

def main():
    parser=argparse.ArgumentParser(description="WheelTagReceipt: offline evidence review.")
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
