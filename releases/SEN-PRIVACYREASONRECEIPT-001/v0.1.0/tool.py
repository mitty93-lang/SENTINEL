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
    from xml.etree import ElementTree as ET
    fields(data,"manifest policy")
    s=data["manifest"]
    if not isinstance(s,str) or len(s)>1024*1024: raise ValueError("Expected bounded XML property list")
    standard='<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">'
    s=s.replace(standard,"",1)
    if "<!" in s: raise ValueError("Unsupported XML declaration")
    try: tree=ET.fromstring(s)
    except ET.ParseError as e: raise ValueError("Malformed property list") from e
    work=[(tree,0)]
    while work:
        n,depth=work.pop()
        if depth>32: raise ValueError("XML nesting limit")
        if n.tag=="dict":
            c=list(n); keys=[x.text for x in c[::2]]
            if len(c)%2 or any(x.tag!="key" for x in c[::2]) or len(keys)!=len(set(keys)): raise ValueError("Malformed or duplicate plist keys")
        work.extend((child,depth+1) for child in n)
    try: parsed=plistlib.loads(s.encode(),fmt=plistlib.FMT_XML)
    except (plistlib.InvalidFileException,ValueError,TypeError,OverflowError) as e: raise ValueError("Malformed property list data") from e
    if not isinstance(parsed,dict): raise ValueError("Expected plist dictionary")
    cat=lambda x:word(x,r"NSPrivacyAccessedAPICategory[A-Za-z0-9]{1,100}")
    def reasons(values):
        vals=[word(v,r"[A-Z0-9]{2,12}\.[0-9]{1,4}") for v in collection(values)]
        if len(set(vals))!=len(vals): raise ValueError("Duplicate reason code")
        return set(vals)
    policy={}
    for r in collection(data["policy"]):
        fields(r,"category allowed_reasons")
        k=cat(r["category"])
        if k in policy: raise ValueError("Duplicate policy category")
        policy[k]=reasons(r["allowed_reasons"])
    found={}
    rows=parsed.get("NSPrivacyAccessedAPITypes",[])
    if not isinstance(rows,list) or len(rows)>20000: raise ValueError("Malformed API category list")
    for r in rows:
        fields(r,"NSPrivacyAccessedAPIType NSPrivacyAccessedAPITypeReasons")
        k=cat(r["NSPrivacyAccessedAPIType"])
        if k in found: raise ValueError("Duplicate manifest category")
        found[k]=reasons(r["NSPrivacyAccessedAPITypeReasons"])
    out={}
    for k in sorted(set(policy)|set(found)):
        issues=[]
        if k not in found: issues.append("required_category_missing")
        if k not in policy: issues.append("category_not_in_policy")
        extra=sorted(found[k]-policy[k]) if k in found and k in policy else []
        if extra: issues.append("reason_not_in_policy")
        out[k]={"state":"review" if issues else "ready","issues":issues,"reasons_outside_policy":extra}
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
