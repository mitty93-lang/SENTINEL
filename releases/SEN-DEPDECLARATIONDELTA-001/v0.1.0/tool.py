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
    fields(data,"schema prior current receipts")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    def version(v): return word(v,r"[A-Za-z0-9][A-Za-z0-9.+_-]{0,63}")
    def declaration(v):
        if v is None: return None
        if not isinstance(v,str) or len(v)>256 or v!=v.strip() or not v or not v.isascii() or not v.isprintable():
            raise ValueError("Invalid declaration")
        return v
    def inventory(rows):
        out={}
        for r in collection(rows):
            fields(r,"name version declaration")
            k=word(r["name"])
            if k in out: raise ValueError("Duplicate component")
            out[k]=(version(r["version"]),declaration(r["declaration"]))
        return out
    old,new=inventory(data["prior"]),inventory(data["current"])
    valid={}
    rr=data["receipts"]
    if not isinstance(rr,list) or len(rr)>20000: raise ValueError("Invalid receipts")
    for r in rr:
        fields(r,"name old_version new_version old_declaration new_declaration")
        k=word(r["name"])
        if k in valid: raise ValueError("Duplicate receipt")
        valid[k]=((version(r["old_version"]),declaration(r["old_declaration"])),
                  (version(r["new_version"]),declaration(r["new_declaration"])))
    out={}
    for k in sorted(old.keys()|new.keys()|valid.keys()):
        before=old.get(k); after=new.get(k); issues=[]
        changed=bool(before and after and before[1]!=after[1])
        if after and after[1] is None: issues.append("current_declaration_missing")
        if after and not before: issues.append("new_component")
        if changed and valid.get(k)!=(before,after): issues.append("change_receipt_missing_or_mismatched")
        if not changed and k in valid: issues.append("receipt_without_declaration_change")
        out[k]={"state":"review" if issues else "ready","issues":issues,"removed":bool(before and not after),
                "declaration_changed":changed}
    return out

def main():
    parser=argparse.ArgumentParser(description="Reconcile local dependency licence declaration changes with version-bound receipts.")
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
