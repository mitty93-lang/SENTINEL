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
    fields(data,"schema as_of inventories reviews")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    today=day(data["as_of"])
    entries={}
    series=defaultdict(list)
    for r in collection(data["inventories"]):
        fields(r,"document edition editor published_on withdrawn_on")
        k=word(r["document"]),word(r["edition"])
        a=day(r["published_on"]); b=day(r["withdrawn_on"]) if r["withdrawn_on"] is not None else None
        if k in entries or a>today or b is not None and not a<b<=today: raise ValueError("Invalid document edition interval")
        entries[k]=(word(r["editor"]),a,b)
        series[k[0]].append((a,b,k[1]))
    receipts={}
    for r in collection(data["reviews"]):
        fields(r,"document edition checked_on expires_on reviewer decision")
        k=word(r["document"]),word(r["edition"])
        a,b=day(r["checked_on"]),day(r["expires_on"])
        if k not in entries or k in receipts or not a<=today or b<a or r["decision"] not in ("approved","hold"): raise ValueError("Invalid review decision")
        receipts[k]=(a,b,word(r["reviewer"]),r["decision"])
    out={}
    for k,intervals in sorted(series.items()):
        entries_out={}
        for start,end,edition in sorted(intervals,key=lambda x:(x[0],x[2])):
            owner,_,_=entries[k,edition]
            r=receipts.get((k,edition)); issues=[]
            if end is None:
                if r:
                    if r[0]<start: issues.append("receipt_predates_publication")
                    if r[1]<today: issues.append("review_expired")
                    if r[2]==owner: issues.append("self_approval")
                    if r[3]=="hold": issues.append("approval_held")
                else: issues.append("review_missing")
            entries_out[edition]={"state":"withdrawn" if end else "published","issues":issues}
        overlapping=set()
        longest_end=0
        longest_label=None
        for a,b,ed in sorted(intervals,key=lambda x:(x[0],x[2])):
            start=a.toordinal(); finish=b.toordinal() if b else date.max.toordinal()+1
            if start<longest_end:
                overlapping.update((longest_label,ed))
            if finish>longest_end:
                longest_end,longest_label=finish,ed
        # Half-open intervals permit same-day withdrawal and replacement.
        for ed in sorted(overlapping): entries_out[ed]["issues"].append("edition_overlap")
        pending=any(e["issues"] for e in entries_out.values())
        out[k]={"state":"review" if pending else "ready","editions":entries_out}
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
