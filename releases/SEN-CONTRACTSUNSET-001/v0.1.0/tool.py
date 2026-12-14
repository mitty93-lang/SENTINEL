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
    fields(data,"schema as_of minimum_notice_days changes consumers acknowledgments")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    today=day(data["as_of"])
    minimum=data["minimum_notice_days"]
    if type(minimum) is not int or not 0<=minimum<=365: raise ValueError("Invalid notice policy")
    consumers=defaultdict(set)
    for row in collection(data["consumers"]):
        fields(row,"contract consumer")
        k,p=word(row["contract"]),word(row["consumer"])
        if p in consumers[k]: raise ValueError("Duplicate consumer")
        consumers[k].add(p)
    changes={}
    for c in collection(data["changes"]):
        fields(c,"change contract revision notice_on retirement_on")
        k,contract,rev=(word(c[x]) for x in ("change","contract","revision"))
        notice,end=day(c["notice_on"]),day(c["retirement_on"])
        if k in changes or contract not in consumers or notice>today or end<notice: raise ValueError("Invalid retirement record")
        changes[k]=(contract,rev,notice,end)
    receipts={}
    for a in collection(data["acknowledgments"]):
        fields(a,"change consumer revision recorded_on disposition")
        k,p=word(a["change"]),word(a["consumer"])
        d=day(a["recorded_on"])
        if k not in changes or p not in consumers[changes[k][0]] or (k,p) in receipts or d>today or a["disposition"] not in ("migrated","not-required","blocked"): raise ValueError("Invalid acknowledgment")
        receipts[k,p]=(word(a["revision"]),d,a["disposition"])
    out={}
    for k,(contract,rev,notice,end) in sorted(changes.items()):
        issues={}
        duration=(end-notice).days
        for p in sorted(consumers[contract]):
            a=receipts.get((k,p)); flags=[]
            if not a: flags.append("receipt_missing")
            else:
                if a[0]!=rev: flags.append("different_revision")
                if a[1]<notice: flags.append("receipt_predates_notice")
                if a[1]>end: flags.append("acknowledged_after_retirement")
                if a[2]=="blocked": flags.append("consumer_blocked")
            if flags: issues[p]=flags
        out[k]={"state":"review" if issues or duration<minimum else "ready","consumer_issues":issues,"notice_days":duration,"minimum_notice_days":minimum}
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
