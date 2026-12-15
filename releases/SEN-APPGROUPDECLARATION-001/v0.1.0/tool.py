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
    import xml.etree.ElementTree as ET
    fields(data,"schema components")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    doctype='<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">'
    appgroups="com.apple.security.application-groups"
    def groups(values):
        if not isinstance(values,list) or len(values)>1024: raise ValueError("Invalid group list")
        out=set()
        for value in values:
            key=word(value,r"group\.[A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)*")
            if len(key)>255 or key in out: raise ValueError("Invalid or duplicate group")
            out.add(key)
        return out
    out={}
    for r in collection(data["components"]):
        fields(r,"id expected entitlements_xml")
        key=word(r["id"]); raw=r["entitlements_xml"]
        if key in out or not isinstance(raw,str) or len(raw)>524288:
            raise ValueError("Invalid component or XML")
        raw=raw.replace(doctype,"",1)
        if "<!" in raw: raise ValueError("Unsupported declaration")
        try: root=ET.fromstring(raw)
        except ET.ParseError as exc: raise ValueError("Invalid entitlement XML") from exc
        if root.tag!="plist" or len(root)!=1 or root[0].tag!="dict": raise ValueError("Expected plist dictionary")
        pairs=list(root[0]); seen=set(); actual=set()
        if len(pairs)%2: raise ValueError("Invalid dictionary")
        for k,v in zip(pairs[::2],pairs[1::2]):
            if k.tag!="key" or len(k) or k.text is None or k.text in seen: raise ValueError("Invalid or duplicate key")
            seen.add(k.text)
            if k.text!=appgroups: continue
            if v.tag!="array" or any(j.tag!="string" or len(j) for j in v): raise ValueError("Invalid entitlement array")
            actual=groups([j.text for j in v])
        expected=groups(r["expected"]); issues=[]
        if expected-actual: issues.append("expected_group_missing")
        if actual-expected: issues.append("unexpected_group")
        out[key]={"state":"review" if issues else "ready","issues":issues,
                  "missing_count":len(expected-actual),"unexpected_count":len(actual-expected)}
    return out

def main():
    parser=argparse.ArgumentParser(description="AppGroupDeclaration: offline evidence review.")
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
