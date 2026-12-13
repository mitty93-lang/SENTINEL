# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Review saved clerical tool declarations against bounded policy."""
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

CLASSES={"public","internal","restricted"}
OPERATIONS={"summarize-text","classify-record","draft-note","extract-metadata"}

def number(v,lo,hi):
    if type(v) is not int or not lo<=v<=hi:
        raise ValueError("Invalid declared bound")
    return v
def enum_rows(values,pool):
    if not isinstance(values,list) or not values or len(values)>len(pool):
        raise ValueError("Invalid labels list")
    out={word(v) for v in values}
    if len(out)!=len(values) or not out<=pool:
        raise ValueError("Duplicate or unsupported label")
    return out
def rows(data,key,max_n):
    values=data[key]
    if not isinstance(values,list) or not 1<=len(values)<=max_n:
        raise ValueError("Invalid policy row count")
    return values
def audit(data):
    fields(data,"schema profiles declarations")
    if type(data["schema"]) is not int or data["schema"]!=1:
        raise ValueError("Expected schema 1")
    policies={}
    for p in rows(data,"profiles",512):
        fields(p,"id operations classes preview approval max_records retention_days")
        k=word(p["id"])
        ops=enum_rows(p["operations"],OPERATIONS); classes=enum_rows(p["classes"],CLASSES)
        if k in policies or type(p["preview"]) is not bool or type(p["approval"]) is not bool:
            raise ValueError("Duplicate policy or invalid boolean requirement")
        policies[k]=(ops,classes,p["preview"],p["approval"],number(p["max_records"],1,10000),number(p["retention_days"],0,365))
    seen=set(); used=set(); report=[]
    for a in rows(data,"declarations",20000):
        fields(a,"id profile operation classes preview approval max_records retention_days")
        k=word(a["id"]); profile=word(a["profile"]); op=word(a["operation"])
        c=enum_rows(a["classes"],CLASSES)
        max_records=number(a["max_records"],1,10000); retention=number(a["retention_days"],0,365)
        if k in seen or op not in OPERATIONS or type(a["preview"]) is not bool or type(a["approval"]) is not bool:
            raise ValueError("Duplicate declaration or invalid operation or boolean")
        seen.add(k); used.add(profile)
        q=policies.get(profile); issues=[]
        if q is None:
            issues.append("missing-profile")
        else:
            ops,classes,preview,approval,max_n,days=q
            if op not in ops:
                issues.append("operation-not-in-profile")
            if not c<=classes:
                issues.append("data-class-outside-profile")
            if preview and not a["preview"]:
                issues.append("preview-required")
            if approval and not a["approval"]:
                issues.append("manual-approval-required")
            if max_records>max_n:
                issues.append("record-bound-too-high")
            if retention>days:
                issues.append("retention-bound-too-high")
        report.append(dict(id=k,profile=profile,status="review" if issues else "matches",issues=issues))
    return dict(declared=len(report),needs_review=sum(bool(x["issues"]) for x in report),
                unused_profiles=sorted(policies.keys()-used),declarations=sorted(report,key=lambda r:r["id"]))
def main():
    p=argparse.ArgumentParser(description=__doc__,epilog=CREDIT)
    p.add_argument("envelope",type=Path); a=p.parse_args()
    print(CREDIT,file=sys.stderr)
    try:
        data,digest=read(a.envelope); result=audit(data)
    except (OSError,ValueError,RecursionError) as exc:
        print(f"Invalid envelope: {exc}",file=sys.stderr)
        return 2
    result["input_sha256"]=digest
    print(json.dumps(result,sort_keys=True,indent=2))
    return int(bool(result["needs_review"]))
if __name__=="__main__":
    sys.exit(main())
