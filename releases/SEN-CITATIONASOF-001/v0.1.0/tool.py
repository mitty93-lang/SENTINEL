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
    from bisect import bisect_right
    fields(data,"schema compiled_on versions citations")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    compiled=day(data["compiled_on"])
    pattern=r"[0-9a-f]{64}"
    series=defaultdict(list)
    ids=set(); moments=set()
    for r in collection(data["versions"]):
        fields(r,"source edition effective_on captured_on sha256")
        s,v=word(r["source"]),word(r["edition"])
        e,c=day(r["effective_on"]),day(r["captured_on"])
        if (s,v) in ids or (s,e) in moments or c>compiled: raise ValueError("Ambiguous or invalid historical edition")
        ids.add((s,v)); moments.add((s,e))
        series[s].append((e,v,c,word(r["sha256"],pattern)))
    for s in series: series[s].sort()
    result={}
    for r in collection(data["citations"]):
        fields(r,"citation source cited_edition as_of evidence_sha256")
        k,s,v=(word(r[x]) for x in ("citation","source","cited_edition"))
        t=day(r["as_of"]); h=word(r["evidence_sha256"],pattern)
        if k in result or t>compiled: raise ValueError("Invalid citation")
        candidates=series.get(s,[])
        ix=bisect_right(candidates,t,key=lambda x:x[0])-1
        best=candidates[ix] if ix>=0 else None
        reasons=[]
        if best is None: reasons.append("no_effective_archived_edition")
        else:
            if best[1]!=v: reasons.append("different_edition_for_date")
            if best[3]!=h: reasons.append("archived_digest_mismatch")
            if best[2]<best[0]: reasons.append("captured_before_effective_date")
        result[k]={"state":"review" if reasons else "ready","issues":reasons,"archived_edition_for_date":best[1] if best else None,"archive_captured_on":best[2].isoformat() if best else None}
    return result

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
