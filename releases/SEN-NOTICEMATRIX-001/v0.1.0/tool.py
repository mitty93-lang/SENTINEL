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
    fields(data,"schema as_of notices screen_requirements reviewed")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    today=day(data["as_of"])
    notices={}
    locale_pattern=r"[a-z]{2,3}(?:-[a-z0-9]{2,8}){0,3}"
    for n in collection(data["notices"]):
        fields(n,"notice locale revision issued_on owner")
        key=word(n["notice"]),word(n["locale"],locale_pattern)
        t=day(n["issued_on"])
        if key in notices or t>today: raise ValueError("Invalid notice")
        notices[key]=(word(n["revision"]),t,word(n["owner"]))
    expected={}
    for r in collection(data["screen_requirements"]):
        fields(r,"screen notice locales")
        screen,notice=word(r["screen"]),word(r["notice"])
        locales=[word(x,locale_pattern) for x in collection(r["locales"])]
        if len(locales)!=len(set(locales)): raise ValueError("Duplicate locale")
        for locale in locales:
            k=screen,notice,locale
            if k in expected: raise ValueError("Duplicate requirement")
            expected[k]=notices.get((notice,locale))
            if len(expected)>200000: raise ValueError("Review exceeds 200000 records")
    evidence={}
    for r in collection(data["reviewed"]):
        fields(r,"screen notice locale revision reviewer reviewed_on disposition")
        k=word(r["screen"]),word(r["notice"]),word(r["locale"],locale_pattern)
        t=day(r["reviewed_on"])
        if k not in expected or k in evidence or t>today or r["disposition"] not in ("confirmed","hold"): raise ValueError("Invalid review receipt")
        evidence[k]=(word(r["revision"]),word(r["reviewer"]),t,r["disposition"])
    out=defaultdict(dict)
    for (screen,notice,locale), current in sorted(expected.items()):
        issues=[]
        a=evidence.get((screen,notice,locale))
        if current is None: issues.append("published_copy_missing")
        if a is None: issues.append("review_missing")
        elif current is not None:
            if a[0]!=current[0]: issues.append("wrong_revision")
            if a[1]==current[2]: issues.append("notice_owner_is_reviewer")
            if a[2]<current[1]: issues.append("review_predates_notice")
        if a is not None and a[3]=="hold": issues.append("review_held")
        out[screen][notice+"/"+locale]={"issues":issues,"current_revision":current[0] if current else None}
    return {k:{"state":"review" if any(v["issues"] for v in rows.values()) else "ready","screen_reviews":rows} for k,rows in out.items()}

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
