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
    fields(data,"schema as_of licenses components notices exceptions")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError()
    at=day(data["as_of"]); comps={}; receipts=defaultdict(list); exc={}; seen=set()
    def label(v):
        return word(v,r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}")
    allowed={label(x) for x in collection(data["licenses"])}
    if len(allowed)!=len(data["licenses"]): raise ValueError()
    for x in collection(data["components"]):
        fields(x,"id version license digest"); k=word(x["id"])
        if k in comps: raise ValueError()
        comps[k]=(label(x["version"]),label(x["license"]),word(x["digest"],r"[0-9a-f]{64}"))
    for key in ("notices","exceptions"):
        if not isinstance(data[key],list) or len(data[key])>20000: raise ValueError()
    for x in data["notices"]:
        fields(x,"component version digest receipt on")
        k=word(x["component"]); v=label(x["version"]); d=word(x["digest"],r"[0-9a-f]{64}"); r=word(x["receipt"]); dt=day(x["on"])
        if k not in comps or r in seen: raise ValueError()
        seen.add(r)
        if dt<=at: receipts[k].append((v,d,r))
    for x in data["exceptions"]:
        fields(x,"component version license digest receipt start end")
        k=word(x["component"]); v=label(x["version"]); lic=label(x["license"]); d=word(x["digest"],r"[0-9a-f]{64}")
        r=word(x["receipt"]); start,end=day(x["start"]),day(x["end"])
        if k not in comps or (k,v,lic,d) in exc or r in seen or end<start: raise ValueError()
        seen.add(r); exc[k,v,lic,d]=r,start,end
    out={}
    for k,(v,lic,d) in sorted(comps.items()):
        eligible=sorted(r for version,digest,r in receipts[k] if version==v and digest==d)
        exemption=exc.get((k,v,lic,d)); applied=exemption is not None and exemption[1]<=at<=exemption[2]
        issues=[]
        if not eligible: issues.append("missing-exact-notice")
        if lic not in allowed and not applied: issues.append("license-label-not-approved")
        out[k]=dict(state="review" if issues else "ready",version=v,license=lic,issues=issues,
                    notice_receipts=eligible,exception_receipt=exemption[0] if applied else None,
                    other_revision_receipts=len(receipts[k])-len(eligible))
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
