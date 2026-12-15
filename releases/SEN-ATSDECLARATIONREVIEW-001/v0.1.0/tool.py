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
    import plistlib
    from xml.etree import ElementTree as E
    fields(data,"plist max_exception_domains")
    cap=data["max_exception_domains"]; s=data["plist"]
    if type(cap) is not int or not 0<=cap<=1000 or not isinstance(s,str) or len(s)>1024*1024: raise ValueError("Invalid plist or policy bound")
    s=s.replace('<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">',"",1)
    if "<!" in s: raise ValueError("Unsupported declaration")
    try: rt=E.fromstring(s)
    except E.ParseError as e: raise ValueError("Malformed XML") from e
    todo=[(rt,0)]
    while todo:
        node,d=todo.pop()
        if d>32: raise ValueError("Excessive plist depth")
        if node.tag=="dict":
            children=list(node); keys=[c.text for c in children[::2]]
            if len(children)%2 or len(keys)!=len(set(keys)) or any(c.tag!="key" for c in children[::2]): raise ValueError("Malformed or duplicate keys")
        todo.extend((child,d+1) for child in node)
    try: p=plistlib.loads(s.encode(),fmt=plistlib.FMT_XML)
    except (plistlib.InvalidFileException,ValueError,TypeError,OverflowError) as e: raise ValueError("Malformed property list") from e
    if not isinstance(p,dict): raise ValueError("Expected root dictionary")
    ats=p.get("NSAppTransportSecurity",{})
    if not isinstance(ats,dict): raise ValueError("Invalid ATS dictionary")
    keys=("NSAllowsArbitraryLoads","NSAllowsArbitraryLoadsInWebContent","NSAllowsArbitraryLoadsForMedia","NSAllowsLocalNetworking")
    flags={k:ats.get(k,False) for k in keys}
    if any(type(x) is not bool for x in flags.values()): raise ValueError("ATS flags must be booleans")
    domains=ats.get("NSExceptionDomains",{})
    if not isinstance(domains,dict) or any(not isinstance(v,dict) for v in domains.values()): raise ValueError("Invalid exception dictionary")
    issues=[k+"_enabled" for k in keys if flags[k]]
    if len(domains)>cap: issues.append("exception_count_exceeded")
    return {"declarations":{"state":"review" if issues else "ready","issues":issues,"exception_domain_count":len(domains)}}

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
