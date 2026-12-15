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
    out={}
    for r in collection(data["profiles"]):
        fields(r,"id minimum_seconds require_subdomains hsts_fields")
        key=word(r["id"]); minimum=r["minimum_seconds"]; require=r["require_subdomains"]; lines=r["hsts_fields"]
        if key in out or type(minimum) is not int or not 1<=minimum<=2**31-1 or type(require) is not bool:
            raise ValueError("Invalid local policy")
        if not isinstance(lines,list) or len(lines)>64 or any(not isinstance(s,str) or len(s)>4096 for s in lines):
            raise ValueError("Invalid field observations")
        issues=[]; seconds=None; declared=False
        if not lines: issues.append("header_missing")
        elif len(lines)!=1: issues.append("repeated_header_fields")
        else:
            directives={}
            for item in lines[0].split(";"):
                if not item.strip(" \t"): continue
                name,sep,value=item.strip(" \t").partition("=")
                name=name.strip(" \t").lower()
                if not re.fullmatch(r"[a-z0-9_-]+",name) or name in directives:
                    issues.append("invalid_or_duplicate_directive"); continue
                directives[name]=value.strip(" \t") if sep else None
            val=directives.get("max-age")
            if not isinstance(val,str) or not re.fullmatch(r'(?:[0-9]{1,10}|"[0-9]{1,10}")',val):
                issues.append("max_age_invalid_or_missing")
            else:
                seconds=int(val.strip('"'))
                if seconds<minimum: issues.append("max_age_below_policy")
            if "includesubdomains" in directives:
                if directives["includesubdomains"] is None: declared=True
                else: issues.append("include_subdomains_has_value")
            if require and not declared: issues.append("subdomain_declaration_required")
        out[key]={"state":"review" if issues else "ready","issues":issues,
                  "declared_max_age_seconds":seconds,"include_subdomains_declared":declared}
    return out

def main():
    parser=argparse.ArgumentParser(description="TransportDeclarationReceipt: offline evidence review.")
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
