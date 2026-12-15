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
    from graphlib import TopologicalSorter, CycleError
    fields(data,"schema modules cohorts")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    graph={}
    for module in collection(data["modules"]):
        fields(module,"id requires")
        k=word(module["id"]); deps=module["requires"]
        if k in graph or not isinstance(deps,list) or len(deps)>256: raise ValueError("Invalid module")
        items=list(map(word,deps))
        if k in items or len(set(items))!=len(items): raise ValueError("Invalid prerequisite list")
        graph[k]=items
    if any(p not in graph for edges in graph.values() for p in edges): raise ValueError("Unknown prerequisite")
    try: tuple(TopologicalSorter(graph).static_order())
    except CycleError as exc: raise ValueError("Cyclic prerequisite declaration") from exc
    out={}; work=0
    for row in collection(data["cohorts"]):
        fields(row,"id completed"); key=word(row["id"])
        if key in out: raise ValueError("Duplicate cohort")
        observed={}; receipts=row["completed"]
        if not isinstance(receipts,list) or len(receipts)>20000: raise ValueError("Invalid receipts")
        for r in receipts:
            fields(r,"module date")
            k=word(r["module"])
            if k not in graph or k in observed: raise ValueError("Unknown or duplicate received module")
            observed[k]=day(r["date"])
        issues=[]
        for mod,when in sorted(observed.items()):
            work+=len(graph[mod])
            if work>1000000: raise ValueError("Evidence scope exceeds comparison limit")
            for dep in sorted(graph[mod]):
                if dep not in observed:
                    issues.append({"module":mod,"prerequisite":dep,"code":"prerequisite_receipt_missing"})
                elif observed[dep]>=when:
                    issues.append({"module":mod,"prerequisite":dep,"code":"prior_completion_not_proven"})
        out[key]={"state":"review" if issues else "ready","completed":len(observed),"issues":issues}
    return out

def main():
    parser=argparse.ArgumentParser(description="CohortPrerequisiteReceipt: offline evidence review.")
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
