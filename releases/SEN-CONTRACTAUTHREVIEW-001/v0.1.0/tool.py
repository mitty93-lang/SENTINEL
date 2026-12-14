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
    fields(data,"contract policy")
    def obj(x):
        if not isinstance(x,dict): raise ValueError("Expected object")
        return x
    doc=obj(data["contract"])
    word(doc.get("openapi"),r"3\.1\.[0-9]+")
    components=obj(doc.get("components",{}))
    known=obj(components.get("securitySchemes",{}))
    for name,s in known.items():
        word(name,r"[A-Za-z0-9._-]{1,128}")
        if "$ref" in obj(s): raise ValueError("References unsupported")
    def decl(rows):
        if not isinstance(rows,list) or len(rows)>100: raise ValueError("Invalid security declaration")
        anon=not rows
        for r in rows:
            r=obj(r)
            anon|=not r
            for name,scopes in r.items():
                if name not in known or not isinstance(scopes,list) or any(not isinstance(x,str) for x in scopes): raise ValueError("Unknown scheme or invalid scopes")
        return anon
    inherited=decl(doc.get("security",[]))
    rules={}
    for r in collection(data["policy"]):
        fields(r,"operationId anonymous_allowed")
        k=word(r["operationId"],r"[A-Za-z0-9._-]{1,128}")
        if k in rules or type(r["anonymous_allowed"]) is not bool: raise ValueError("Invalid operation policy")
        rules[k]=r["anonymous_allowed"]
    out={}
    for path in obj(doc.get("paths")).values():
        if "$ref" in obj(path): raise ValueError("Path references unsupported")
        for method in ("get","head","put","post","delete","patch","options","trace"):
            if method not in path: continue
            p=obj(path[method]); k=word(p.get("operationId"),r"[A-Za-z0-9._-]{1,128}")
            if k in out: raise ValueError("Duplicate operation ID")
            local="security" in p
            anon=decl(p["security"]) if local else inherited
            issues=[]
            if k not in rules: issues.append("operation_missing_from_policy")
            elif anon and not rules[k]: issues.append("required_security_not_declared")
            out[k]={"state":"review" if issues else "ready","declaration":"operation" if local else "inherited","issues":issues}
    for k in rules.keys()-out.keys(): out[k]={"state":"review","issues":["contract_operation_missing"]}
    if not out: raise ValueError("No operations")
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
