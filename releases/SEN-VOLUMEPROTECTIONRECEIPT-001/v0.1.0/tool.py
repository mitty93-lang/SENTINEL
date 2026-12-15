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
    fields(data,"schema required volumes")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    required=set()
    for value in collection(data["required"]):
        v=word(value)
        if v in required: raise ValueError("Duplicate required volume")
        required.add(v)
    seen={}
    rows=data["volumes"]
    if not isinstance(rows,list) or len(rows)>20000: raise ValueError("Invalid evidence list")
    for r in rows:
        fields(r,"id VolumeStatus ProtectionStatus EncryptionPercentage")
        k=word(r["id"]); percentage=r["EncryptionPercentage"]
        if k in seen or (percentage is not None and (type(percentage) is not int or not 0<=percentage<=100)):
            raise ValueError("Invalid volume evidence")
        for term in ("VolumeStatus","ProtectionStatus"):
            if r[term] is not None: word(r[term],r"[A-Za-z][A-Za-z0-9]{0,45}")
        seen[k]=r
    out={}
    for k in sorted(required):
        issues=[]
        if k not in seen: issues.append("missing_receipt")
        else:
            r=seen[k]
            state=r["VolumeStatus"]; current=r["ProtectionStatus"]; percent=r["EncryptionPercentage"]
            if state is None: issues.append("volume_state_unknown")
            elif state!="FullyEncrypted": issues.append("volume_not_reported_fully_encrypted")
            if current=="Off": issues.append("protection_off")
            elif current!="On": issues.append("protection_unknown")
            if percent is None: issues.append("percentage_unknown")
            elif percent!=100: issues.append("percentage_below_100")
        out[k]={"state":"review" if issues else "ready","issues":issues}
    return out

def main():
    parser=argparse.ArgumentParser(description="VolumeProtectionReceipt: offline evidence review.")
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
