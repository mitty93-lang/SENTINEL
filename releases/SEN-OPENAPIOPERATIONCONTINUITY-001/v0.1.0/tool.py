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
    fields(data,"schema prior candidate")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    methods=set("get put post delete options head patch trace".split())
    def index(doc):
        if not isinstance(doc,dict): raise ValueError("Expected OpenAPI object")
        word(doc.get("openapi"),r"3\.1\.[0-9]+")
        paths=doc.get("paths")
        if not isinstance(paths,dict) or len(paths)>20000: raise ValueError("Invalid Paths Object")
        ids={}; locations={}
        for path,item in paths.items():
            if path.startswith("x-"): continue
            if not path.startswith("/") or len(path)>512 or not isinstance(item,dict) or "$ref" in item:
                raise ValueError("Unsupported Path Item")
            for method,op in item.items():
                if method not in methods: continue
                if not isinstance(op,dict) or "$ref" in op: raise ValueError("Invalid inline operation")
                k=word(op.get("operationId"),r"[A-Za-z][A-Za-z0-9_.-]{0,100}")
                if k in ids: raise ValueError("Duplicate operation id")
                deprecated=op.get("deprecated",False)
                if type(deprecated) is not bool: raise ValueError("Invalid deprecation flag")
                ids[k]=((path,method),deprecated)
                locations[(path,method)]=k
        return ids,locations
    old,_=index(data["prior"]); new,positions=index(data["candidate"]); out={}
    for k,(position,was_deprecated) in old.items():
        issues=[]
        if k not in new: issues.append("identifier_replaced" if position in positions else "operation_removed")
        else:
            pos,deprecated=new[k]
            if position!=pos: issues.append("operation_moved")
            if was_deprecated!=deprecated: issues.append("deprecation_state_changed")
        out[k]={"state":"review" if issues else "ready","issues":issues}
    for k in new.keys()-old.keys(): out[k]={"state":"ready","issues":[],"new_operation":True}
    return out

def main():
    parser=argparse.ArgumentParser(description="Review stable OpenAPI 3.1 operation identifiers.")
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
