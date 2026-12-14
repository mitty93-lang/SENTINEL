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
    fields(data, "schema as_of freshness_days programs roster receipts")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    as_of=day(data["as_of"])
    limit=data["freshness_days"]
    if type(limit) is not int or not 1<=limit<=365: raise ValueError("Freshness must be 1–365 days")
    owners={}
    for row in collection(data["roster"]):
        fields(row,"owner from_date through_date")
        owner=word(row["owner"])
        start,end=day(row["from_date"]),day(row["through_date"])
        if owner in owners or start>end: raise ValueError("Invalid roster interval")
        owners[owner]=(start,end)
    receipts={}
    for row in collection(data["receipts"]):
        fields(row,"receipt_id program revision kind checked_on outcome")
        key=word(row["receipt_id"])
        if key in receipts: raise ValueError("Duplicate receipt")
        checked=day(row["checked_on"])
        if checked>as_of: raise ValueError("Future receipt")
        if row["kind"] not in ("acknowledgment","fallback","policy") or row["outcome"] not in ("pass","fail"): raise ValueError("Invalid receipt")
        receipts[key]=(word(row["program"]),word(row["revision"]),row["kind"],checked,row["outcome"])
    result={}
    seen=set()
    for row in collection(data["programs"]):
        fields(row,"program revision primary backup acknowledgment fallback policy")
        program,revision=word(row["program"]),word(row["revision"])
        if program in result: raise ValueError("Duplicate program")
        primary,backup=word(row["primary"]),word(row["backup"])
        issues=[]
        if primary==backup: issues.append("no_separate_backup")
        for role,owner in (("primary",primary),("backup",backup)):
            if owner not in owners or not owners[owner][0]<=as_of<=owners[owner][1]: issues.append(role+"_inactive")
        for kind in ("acknowledgment","fallback","policy"):
            rid=word(row[kind]); record=receipts.get(rid)
            if record is None:
                issues.append(kind+"_missing")
                continue
            seen.add(rid)
            if record[:3]!=(program,revision,kind): issues.append(kind+"_wrong_binding")
            elif record[4]!="pass": issues.append(kind+"_failed")
            elif (as_of-record[3]).days>limit: issues.append(kind+"_expired")
        result[program]={"state":"review" if issues else "ready","issues":issues,"revision":revision}
    if seen!=receipts.keys(): raise ValueError("Unreferenced receipt")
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
