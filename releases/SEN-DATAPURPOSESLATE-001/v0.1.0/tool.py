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
    fields(data,"schema as_of class_policies releases decisions")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    as_of=day(data["as_of"])
    rules={}
    for c in collection(data["class_policies"]):
        fields(c,"class max_days approved_uses")
        k=word(c["class"]); n=c["max_days"]
        uses=[word(u) for u in collection(c["approved_uses"])]
        if k in rules or type(n) is not int or not 0<=n<=365 or len(uses)!=len(set(uses)): raise ValueError("Invalid class policy")
        rules[k]=(n,set(uses))
    releases={}
    for r in collection(data["releases"]):
        fields(r,"release revision contact changed_on entries")
        k=word(r["release"]); t=day(r["changed_on"])
        if k in releases or t>as_of: raise ValueError("Invalid release")
        entries={}
        for e in collection(r["entries"]):
            fields(e,"entry class purpose retention_days")
            key,c,p=(word(e[x]) for x in ("entry","class","purpose"))
            n=e["retention_days"]
            if key in entries or c not in rules or type(n) is not int or not 0<=n<=365: raise ValueError("Invalid declaration")
            entries[key]=(c,p,n)
        releases[k]=(word(r["revision"]),word(r["contact"]),t,entries)
    receipts={}
    for r in collection(data["decisions"]):
        fields(r,"release revision reviewer on decision")
        k=word(r["release"]); t=day(r["on"])
        if k not in releases or k in receipts or t>as_of or r["decision"] not in ("approve","hold"): raise ValueError("Invalid decision")
        receipts[k]=(word(r["revision"]),word(r["reviewer"]),t,r["decision"])
    result={}
    for k,(rev,contact,changed,entries) in releases.items():
        issues=[]; entries_out={}
        for key,(c,p,n) in sorted(entries.items()):
            maximum,uses=rules[c]
            reasons=[]
            if p not in uses: reasons.append("purpose_not_declared")
            if n>maximum: reasons.append("retention_above_policy")
            if reasons: entries_out[key]=reasons
        r=receipts.get(k)
        if r is None: issues.append("review_missing")
        else:
            if r[0]!=rev: issues.append("other_revision")
            if r[1]==contact: issues.append("self_approval")
            if r[2]<changed: issues.append("review_before_change")
            if r[3]=="hold": issues.append("review_held")
        result[k]={"state":"review" if issues or entries_out else "ready","issues":issues,"entry_issues":entries_out}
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
