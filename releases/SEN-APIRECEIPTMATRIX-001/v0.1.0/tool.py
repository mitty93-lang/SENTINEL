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
    fields(data,"schema as_of supported_bands releases receipts")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    as_of=day(data["as_of"])
    band={}
    for b in collection(data["supported_bands"]):
        fields(b,"band min_api max_api")
        k=word(b["band"])
        lo,hi=b["min_api"],b["max_api"]
        if k in band or type(lo) is not int or type(hi) is not int or not 1<=lo<=hi<=1000: raise ValueError("Invalid API band")
        if any(not (hi<x or lo>y) for x,y in band.values()): raise ValueError("Overlapping policy bands")
        band[k]=(lo,hi)
    releases={}
    for r in collection(data["releases"]):
        fields(r,"build prepared_on min_api latest_supported_api digest owner")
        k=word(r["build"])
        d=day(r["prepared_on"])
        lower,upper=r["min_api"],r["latest_supported_api"]
        if k in releases or d>as_of or type(lower) is not int or type(upper) is not int or not 1<=lower<=upper<=1000: raise ValueError("Invalid build declaration")
        regions={x:(max(lower,lo),min(upper,hi)) for x,(lo,hi) in band.items() if max(lower,lo)<=min(upper,hi)}
        if sum(hi-lo+1 for lo,hi in regions.values())!=upper-lower+1: raise ValueError("Release API span is outside declared policy")
        releases[k]=(d,word(r["digest"],r"[0-9a-f]{64}"),word(r["owner"]),regions)
    recorded=defaultdict(dict)
    for r in collection(data["receipts"]):
        fields(r,"build band api observed_on digest reviewer outcome")
        k,x=word(r["build"]),word(r["band"])
        t=day(r["observed_on"])
        api=r["api"]
        if k not in releases or x not in releases[k][3] or x in recorded[k] or not releases[k][0]<=t<=as_of or type(api) is not int or r["outcome"] not in ("pass","fail","unverified"): raise ValueError("Invalid receipt")
        recorded[k][x]=(api,word(r["digest"],r"[0-9a-f]{64}"),word(r["reviewer"]),r["outcome"])
    result={}
    for k,(_,dig,owner,regions) in releases.items():
        issues={}
        for x,(lo,hi) in sorted(regions.items()):
            r=recorded[k].get(x)
            flags=[]
            if r is None: flags.append("receipt_missing")
            else:
                if not lo<=r[0]<=hi: flags.append("outside_claimed_band")
                if r[1]!=dig: flags.append("different_build_digest")
                if r[2]==owner: flags.append("reviewer_is_build_owner")
                if r[3]!="pass": flags.append("check_"+r[3])
            if flags: issues[x]=flags
        result[k]={"state":"review" if issues else "ready","band_issues":issues,"bands_required":len(regions)}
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
