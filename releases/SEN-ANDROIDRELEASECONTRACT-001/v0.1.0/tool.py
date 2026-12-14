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
    import xml.etree.ElementTree as ET
    fields(data,"manifest policy")
    p=data["policy"]
    fields(p,"package prior_version_code minimum_sdk minimum_target_sdk")
    pid=word(p["package"],r"[A-Za-z][A-Za-z0-9_.]{1,239}")
    nums=[p[k] for k in ("prior_version_code","minimum_sdk","minimum_target_sdk")]
    if any(type(v) is not int or not 0<=v<=2147483647 for v in nums) or min(nums[1:])<1: raise ValueError("Invalid policy")
    prior,low,target=nums
    s=data["manifest"]
    if not isinstance(s,str) or len(s)>1024*1024 or "<!" in s: raise ValueError("Expected bounded plain XML")
    try: m=ET.fromstring(s)
    except ET.ParseError as e: raise ValueError("Invalid manifest XML") from e
    ns="{http://schemas.android.com/apk/res/android}"
    if m.tag!="manifest" or len(m.findall("application"))!=1 or len(m.findall("uses-sdk"))!=1: raise ValueError("Expected merged manifest with one application and uses-sdk")
    def number(o,k): return int(word(o.get(ns+k),r"[0-9]{1,10}"))
    sdk=m.find("uses-sdk"); app=m.find("application")
    issues=[]; version=number(m,"versionCode"); minsdk=number(sdk,"minSdkVersion"); targetsdk=number(sdk,"targetSdkVersion")
    if m.get("package")!=pid: issues.append("package_mismatch")
    if version<=prior: issues.append("version_not_increased")
    if minsdk<low: issues.append("minimum_sdk_below_policy")
    if targetsdk<target: issues.append("target_sdk_below_policy")
    if targetsdk<minsdk: issues.append("target_sdk_below_minimum")
    for att in ("debuggable","testOnly"):
        v=app.get(ns+att,"false")
        if v not in ("true","false"): raise ValueError("Unresolved flag")
        if v=="true": issues.append(att+"_enabled")
    return {"manifest":{"state":"review" if issues else "ready","issues":issues,"version_code":version,"min_sdk":minsdk,"target_sdk":targetsdk}}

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
