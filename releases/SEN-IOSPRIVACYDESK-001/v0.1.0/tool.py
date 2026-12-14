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
    fields(data,"schema required_components allowed_apis allowed_data manifests")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError()
    def token(s):
        return word(s,r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}")
    def tags(v):
        if not isinstance(v,list) or len(v)>1024: raise ValueError()
        r={token(x) for x in v}
        if len(r)!=len(v): raise ValueError()
        return r
    need=tags(data["required_components"]); apis={}; kinds={}; out={}
    if not need: raise ValueError()
    for key in ("allowed_apis","allowed_data","manifests"):
        if not isinstance(data[key],list) or len(data[key])>1024: raise ValueError()
    for x in data["allowed_apis"]:
        fields(x,"id reasons"); k=token(x["id"])
        if k in apis: raise ValueError()
        apis[k]=tags(x["reasons"])
    for x in data["allowed_data"]:
        fields(x,"id allow_linked purposes"); k=token(x["id"])
        if k in kinds or type(x["allow_linked"]) is not bool: raise ValueError()
        kinds[k]=x["allow_linked"],tags(x["purposes"])
    for x in data["manifests"]:
        fields(x,"id plist"); k=token(x["id"]); p=x["plist"]; flags=[]
        if k in out or not isinstance(p,dict): raise ValueError()
        if k not in need: flags.append(dict(issue="unexpected-component"))
        if "NSPrivacyTracking" in p and type(p["NSPrivacyTracking"]) is not bool: raise ValueError()
        if p.get("NSPrivacyTracking") is True or p.get("NSPrivacyTrackingDomains"): flags.append(dict(issue="tracking-declared"))
        for key in ("NSPrivacyAccessedAPITypes","NSPrivacyCollectedDataTypes"):
            q=p.get(key,[])
            if not isinstance(q,list) or len(q)>1024: raise ValueError()
            seen=set()
            for r in q:
                if key=="NSPrivacyAccessedAPITypes":
                    fields(r,"NSPrivacyAccessedAPIType NSPrivacyAccessedAPITypeReasons")
                    label=token(r["NSPrivacyAccessedAPIType"]); values=tags(r["NSPrivacyAccessedAPITypeReasons"])
                    if label not in apis or not values or values-apis.get(label,set()):
                        flags.append(dict(issue="api-reasons-not-approved",label=label,undeclared_reasons=sorted(values-apis.get(label,set()))))
                else:
                    fields(r,"NSPrivacyCollectedDataType NSPrivacyCollectedDataTypeLinked NSPrivacyCollectedDataTypeTracking NSPrivacyCollectedDataTypePurposes")
                    label=token(r["NSPrivacyCollectedDataType"]); values=tags(r["NSPrivacyCollectedDataTypePurposes"])
                    linked=r["NSPrivacyCollectedDataTypeLinked"]; tracking=r["NSPrivacyCollectedDataTypeTracking"]
                    if type(linked) is not bool or type(tracking) is not bool: raise ValueError()
                    allowed=kinds.get(label)
                    if allowed is None or not values or values-allowed[1] or (linked and not allowed[0]) or tracking:
                        flags.append(dict(issue="data-declaration-not-approved",label=label))
                if label in seen: raise ValueError()
                seen.add(label)
        out[k]=dict(state="review" if flags else "ready",blockers=flags)
    for k in need-out.keys(): out[k]=dict(state="review",blockers=[dict(issue="missing-component-manifest")])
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
