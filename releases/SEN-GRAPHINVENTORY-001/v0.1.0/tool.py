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
    fields(data,"before after")
    def parse(doc):
        if not isinstance(doc,dict) or doc.get("bomFormat")!="CycloneDX" or doc.get("specVersion") not in ("1.5","1.6"): raise ValueError("Expected CycloneDX 1.5/1.6")
        def ref(o):
            if not isinstance(o,dict): raise ValueError("Invalid component")
            return word(o.get("bom-ref"),r"[^\s]{1,512}")
        meta=doc.get("metadata")
        if not isinstance(meta,dict): raise ValueError("Invalid metadata")
        root=ref(meta.get("component"))
        byref={}; used=set()
        for o in collection(doc.get("components")):
            k=ref(o); p=word(o.get("purl"),r"pkg:[^\s]{1,511}")
            if k==root or k in byref or p in used: raise ValueError("Duplicate identity")
            if o.get("components"): raise ValueError("Nested component inventories unsupported")
            byref[k]=p; used.add(p)
        edges={}; all_refs={root,*byref}
        for row in collection(doc.get("dependencies")):
            if not isinstance(row,dict): raise ValueError("Invalid dependency row")
            a=word(row.get("ref"),r"[^\s]{1,512}")
            dst=row.get("dependsOn")
            if a not in all_refs or a in edges or not isinstance(dst,list) or len(dst)>5000: raise ValueError("Invalid dependency entry")
            ids=[word(v,r"[^\s]{1,512}") for v in dst]
            if len(ids)!=len(set(ids)) or not set(ids)<=all_refs: raise ValueError("Duplicate or unresolved dependency")
            edges[a]=ids
        if set(edges)!=all_refs: raise ValueError("Missing dependency rows; declare leaves explicitly")
        stack=list(edges[root]); seen={root}
        while stack:
            k=stack.pop()
            if k not in seen:
                seen.add(k); stack.extend(edges[k])
        direct={byref[v] for v in edges[root] if v!=root}
        transit={byref[v] for v in seen if v!=root}-direct
        return direct,transit,set(byref.values())-direct-transit
    a,b=parse(data["before"]),parse(data["after"])
    out={}
    for i,name in enumerate(("direct","transitive","unlinked")):
        added,removed=sorted(b[i]-a[i]),sorted(a[i]-b[i])
        out[name]={"state":"review" if added or removed else "ready","added":added,"removed":removed}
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
