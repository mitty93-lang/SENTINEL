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
    fields(data,"schema groups")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    def size(x):
        if type(x) is not int or not 0<=x<=10**15: raise ValueError("Invalid byte count")
        return x
    out={}; entries=0
    for r in collection(data["groups"]):
        fields(r,"id max_unique_bytes max_per_image_bytes images")
        k=word(r["id"]); global_limit=size(r["max_unique_bytes"]); local_limit=size(r["max_per_image_bytes"])
        if k in out: raise ValueError("Duplicate group")
        union={}; all_image_totals={}
        for im in collection(r["images"]):
            fields(im,"id layers"); i=word(im["id"])
            if i in all_image_totals: raise ValueError("Duplicate image")
            local={}
            for descriptor in collection(im["layers"]):
                fields(descriptor,"digest size")
                entries+=1
                if entries>250000: raise ValueError("Descriptor limit exceeded")
                digest=word(descriptor["digest"],r"sha256:[0-9a-f]{64}")
                n=size(descriptor["size"])
                if digest in union and union[digest]!=n:
                    raise ValueError("Conflicting sizes for one digest")
                union[digest]=n; local[digest]=n
            all_image_totals[i]=sum(local.values())
        total=sum(union.values()); over=sorted(i for i,n in all_image_totals.items() if n>local_limit)
        out[k]={"state":"review" if total>global_limit or over else "ready",
                "union_declared_bytes":total,"unique_descriptors":len(union),
                "above_group_budget":total>global_limit,"images_above_limit":over,
                "unique_declared_bytes_by_image":all_image_totals}
    return out

def main():
    parser=argparse.ArgumentParser(description="LayerBudgetReceipt: offline evidence review.")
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
