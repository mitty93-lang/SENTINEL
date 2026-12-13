# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Review inherited role permissions against explicit local policies."""
import argparse
from collections import defaultdict
import heapq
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

def identifiers(items, limit=256):
    if not isinstance(items,list) or len(items)>limit:
        raise ValueError("Invalid list of identifiers")
    result={word(v,r"[a-z0-9][a-z0-9_.:-]{0,63}") for v in items}
    if len(result)!=len(items):
        raise ValueError("Repeated list identifier")
    return result

def audit(data):
    fields(data,"schema roles conflicts")
    if type(data["schema"]) is not int or data["schema"]!=1:
        raise ValueError("Expected schema 1")
    if not isinstance(data["roles"],list) or not 1<=len(data["roles"])<=2000:
        raise ValueError("Expected 1 to 2000 roles")
    catalog={}
    for row in data["roles"]:
        fields(row,"id inherits direct allow require")
        key=word(row["id"])
        if key in catalog:
            raise ValueError("Duplicate role")
        parents=identifiers(row["inherits"],32)
        direct, allow, require=map(identifiers,(row["direct"],row["allow"],row["require"]))
        if not require<=allow:
            raise ValueError("Required permissions must be allowed")
        catalog[key]=(parents,direct,allow,require)
    pairs_in=data["conflicts"]
    if not isinstance(pairs_in,list) or len(pairs_in)>128:
        raise ValueError("Expected up to 128 conflict pairs")
    conflicts=set()
    for pair in pairs_in:
        p=tuple(sorted(identifiers(pair,2)))
        if len(p)!=2 or p in conflicts:
            raise ValueError("Invalid or repeated permission pair")
        conflicts.add(p)
    children=defaultdict(set)
    incoming={}
    for key,(parents,*_) in catalog.items():
        if not parents<=catalog.keys():
            raise ValueError("Unknown parent role")
        incoming[key]=len(parents)
        for parent in parents:
            children[parent].add(key)
    queue=[key for key,count in incoming.items() if not count]
    heapq.heapify(queue)
    effective={}
    result=[]
    while queue:
        key=heapq.heappop(queue)
        parents,direct,allow,require=catalog[key]
        grants={p:key for p in direct}
        for parent in sorted(parents):
            for permission,source in effective[parent].items():
                grants.setdefault(permission,source)
            if len(grants)>512:
                raise ValueError("Role exceeds 512 effective permissions")
        effective[key]=grants
        extra=sorted(grants.keys()-allow)
        missing=sorted(require-grants.keys())
        combo=[list(pair) for pair in sorted(conflicts) if all(x in grants for x in pair)]
        result.append({"role":key,"effective_count":len(grants),
                       "unexpected":[{"permission":p,"source_role":grants[p]} for p in extra],
                       "missing_required":missing,"conflicts":combo})
        for child in children[key]:
            incoming[child]-=1
            if incoming[child]==0:
                heapq.heappush(queue,child)
    if len(result)!=len(catalog):
        raise ValueError("Role inheritance contains a cycle")
    status="review" if any(a["unexpected"] or a["missing_required"] or a["conflicts"] for a in result) else "pass"
    return {"schema":1,"status":status,"roles":sorted(result,key=lambda r:r["role"])}

def main():
    print(CREDIT,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("packet",type=Path)
    args=p.parse_args()
    try:
        packet,digest=read(args.packet)
        result=audit(packet)
    except (OSError,ValueError,RecursionError) as e:
        print("RoleFold input rejected: "+(str(e) if type(e) is ValueError else type(e).__name__),file=sys.stderr)
        return 2
    result["input_sha256"]=digest
    print(json.dumps(result,indent=2,sort_keys=True))
    return int(result["status"]!="pass")

if __name__=="__main__":
    sys.exit(main())
