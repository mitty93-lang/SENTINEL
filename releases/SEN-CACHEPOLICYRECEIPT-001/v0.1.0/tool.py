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
    fields(data,"schema profiles")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    token=r"[!#$%&'*+.^_\x60|~0-9A-Za-z-]+"
    part=re.compile(r"\s*("+token+r")(?:[ \t]*=[ \t]*("+token+r'|"(?:[ !#-\[\]-~]|\\[ -~])*"))?[ \t]*(,|$)')
    out={}
    for r in collection(data["profiles"]):
        fields(r,"id policy fields"); k=word(r["id"]); policy=word(r["policy"]); lines=r["fields"]
        if k in out or policy not in ("no-storage","no-shared-storage"): raise ValueError("Invalid profile")
        if not isinstance(lines,list) or len(lines)>32 or any(not isinstance(x,str) or len(x)>2048 or any(ord(c)<32 and c!="\t" or ord(c)>126 for c in x) for x in lines):
            raise ValueError("Invalid field list")
        issues=[]; seen={}
        if not lines: issues.append("cache_control_missing")
        for line in lines:
            end=0
            while end<len(line):
                m=part.match(line,end)
                if not m:
                    issues.append("unsupported_directive_syntax"); break
                name,value,separator=m.groups(); name=name.lower()
                if name in seen: issues.append("duplicate_directive")
                seen[name]=value
                end=m.end()
                if separator and end==len(line): issues.append("unsupported_directive_syntax")
            if not line.strip(): issues.append("unsupported_directive_syntax")
        forbidden=("public","s-maxage")
        if any(x in seen for x in forbidden): issues.append("shared_cache_directive_conflicts_with_policy")
        good_no_store="no-store" in seen and seen["no-store"] is None
        good_private="private" in seen and seen["private"] is None
        if "no-store" in seen and not good_no_store: issues.append("no_store_has_argument")
        if not good_no_store and (policy=="no-storage" or not good_private):
            issues.append("required_cache_declaration_missing")
        out[k]={"state":"review" if issues else "ready","issues":sorted(set(issues))}
    return out

def main():
    parser=argparse.ArgumentParser(description="CachePolicyReceipt: offline evidence review.")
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
