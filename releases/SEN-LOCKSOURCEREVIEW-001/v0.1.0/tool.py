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
    from urllib.parse import urlsplit
    import base64
    fields(data,"lockfile allowed_hosts")
    doc=data["lockfile"]
    if not isinstance(doc,dict) or type(doc.get("lockfileVersion")) is not int or doc["lockfileVersion"]!=3: raise ValueError("Expected npm lockfile v3")
    pkgs=doc.get("packages")
    if not isinstance(pkgs,dict) or "" not in pkgs or len(pkgs)>20000: raise ValueError("Invalid package inventory")
    hosts={word(x,r"[A-Za-z0-9][A-Za-z0-9.-]{0,251}").lower() for x in collection(data["allowed_hosts"])}
    issues=Counter()
    for k,p in pkgs.items():
        if k=="": continue
        if not isinstance(p,dict) or not k.startswith("node_modules/") or p.get("link"): raise ValueError("Expected registry dependency")
        v=p.get("resolved")
        if not isinstance(v,str) or len(v)>2048 or re.search(r"[\s\\]",v): issues["missing_or_invalid_source"]+=1
        else:
            u=urlsplit(v)
            if u.scheme!="https" or u.username is not None or u.password is not None or u.query or u.fragment or u.hostname not in hosts or u.port not in (None,443): issues["source_outside_policy"]+=1
        d=p.get("integrity"); ok=False
        if isinstance(d,str) and re.fullmatch(r"sha512-[A-Za-z0-9+/]{86}==",d):
            raw=base64.b64decode(d[7:],validate=True)
            ok=len(raw)==64 and base64.b64encode(raw).decode()==d[7:]
        if not ok: issues["missing_or_invalid_sha512"]+=1
    return {"inventory":{"state":"review" if issues else "ready","issue_counts":dict(issues),"checked_packages":len(pkgs)-1}}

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
