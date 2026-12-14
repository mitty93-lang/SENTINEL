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
    fields(data,"baseline candidate")
    def parse(s):
        fields(s,"type properties required additionalProperties")
        if s["type"]!="object" or s["additionalProperties"] is not False: raise ValueError("Expected flat closed object schema")
        raw=s["properties"]; req=s["required"]
        if not isinstance(raw,dict) or len(raw)>5000 or not isinstance(req,list): raise ValueError("Invalid object schema")
        out={}
        for k,p in raw.items():
            word(k,r"[A-Za-z0-9_-]{1,128}")
            if not isinstance(p,dict) or set(p) not in ({"type"},{"type","enum"}): raise ValueError("Unsupported field keywords")
            t=p["type"]
            if t not in ("string","integer","number","boolean","null"): raise ValueError("Unsupported field type")
            enum=None
            if "enum" in p:
                e=p["enum"]
                if t!="string" or not isinstance(e,list) or not 1<=len(e)<=1000 or any(not isinstance(v,str) or len(v)>256 for v in e) or len(set(e))!=len(e): raise ValueError("Unsupported string enum")
                enum=set(e)
            out[k]=(t,enum)
        req=[word(k,r"[A-Za-z0-9_-]{1,128}") for k in req]
        if len(req)!=len(set(req)) or not set(req)<=out.keys(): raise ValueError("Invalid required fields")
        return out,set(req)
    op,orr=parse(data["baseline"]); np,nrr=parse(data["candidate"])
    out={}
    for k in sorted(op.keys()|np.keys()):
        issues=[]
        if k in nrr-orr: issues.append("newly_required")
        if k in op and k not in np: issues.append("known_property_removed")
        if k in op and k in np:
            a,ae=op[k]; b,be=np[k]
            if a!=b and (a,b)!=("integer","number"): issues.append("accepted_type_changed")
            if a==b=="string" and be is not None and (ae is None or not ae<=be): issues.append("accepted_values_narrowed")
        out[k]={"state":"review" if issues else "ready","issues":issues}
    if not out: return {"schema":{"state":"ready","issues":[]}}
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
