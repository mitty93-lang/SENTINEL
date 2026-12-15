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
    fields(data,"schema certificates")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    def names(rows,allow_wildcard):
        if not isinstance(rows,list) or len(rows)>2000: raise ValueError("Invalid names list")
        seen=set()
        for raw in rows:
            if not isinstance(raw,str) or not raw.isascii(): raise ValueError("Expected ASCII DNS name")
            value=raw.removesuffix(".").lower()
            check=value[2:] if allow_wildcard and value.startswith("*.") else value
            parts=check.split(".")
            if len(value)>253 or len(parts)<2 or any(not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?",s) for s in parts):
                raise ValueError("Invalid DNS label")
            if value in seen: raise ValueError("Duplicate canonical DNS name")
            seen.add(value)
        return seen
    out={}
    for r in collection(data["certificates"]):
        fields(r,"id expected_dns observed_dns")
        k=word(r["id"])
        if k in out: raise ValueError("Duplicate certificate")
        expected=names(r["expected_dns"],False); observed=names(r["observed_dns"],True)
        if not expected: raise ValueError("Expected DNS set cannot be empty")
        missing=len(expected-observed); surplus=len(observed-expected)
        wildcards=sum(x.startswith("*.") for x in observed)
        out[k]={"state":"review" if missing or surplus else "ready","missing_literal_names":missing,
                "unapproved_names":surplus,"observed_wildcards":wildcards}
    return out

def main():
    parser=argparse.ArgumentParser(description="CertificateNameReceipt: offline evidence review.")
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
