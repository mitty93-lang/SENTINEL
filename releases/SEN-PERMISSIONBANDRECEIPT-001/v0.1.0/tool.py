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
    fields(data,"schema components")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    ns="{http://schemas.android.com/apk/res/android}"
    def api(v):
        if type(v) is not int or not 1<=v<=200: raise ValueError("Invalid API level")
        return v
    def name(v): return word(v,r"[A-Za-z][A-Za-z0-9_]*(?:\.[A-Za-z][A-Za-z0-9_]*)+")
    def mask(start,end):
        return ((1<<(end-start+1))-1)<<start if start<=end else 0
    out={}
    for c in collection(data["components"]):
        fields(c,"id from_api through_api manifest_xml policy")
        k=word(c["id"]); lo,hi=api(c["from_api"]),api(c["through_api"]); raw=c["manifest_xml"]
        if lo>hi or k in out or not isinstance(raw,str) or len(raw)>524288 or "<!" in raw:
            raise ValueError("Invalid evidence or API band")
        try: root=ET.fromstring(raw)
        except ET.ParseError as exc: raise ValueError("Invalid manifest") from exc
        if root.tag!="manifest": raise ValueError("Expected manifest root")
        actual=defaultdict(int); allowed=defaultdict(int)
        for node in root:
            if node.tag not in ("uses-permission","uses-permission-sdk-23"): continue
            key=name(node.get(ns+"name")); upper=node.get(ns+"maxSdkVersion")
            if upper is not None:
                upper=api(int(word(upper,r"[1-9][0-9]{0,2}")))
            actual[key]|=mask(max(lo,23 if node.tag.endswith("-23") else 1),min(hi,upper if upper is not None else hi))
        rules=c["policy"]
        if not isinstance(rules,list) or len(rules)>20000: raise ValueError("Invalid policy list")
        for r in rules:
            fields(r,"permission from_api through_api")
            key=name(r["permission"]); lower,upper=api(r["from_api"]),api(r["through_api"])
            if lower>upper: raise ValueError("Inverted allowed band")
            allowed[key]|=mask(max(lo,lower),min(hi,upper))
        up=sum((v&~allowed[key]).bit_count() for key,v in actual.items())
        down=sum((v&~actual[key]).bit_count() for key,v in allowed.items())
        out[k]={"state":"review" if up or down else "ready","unexpected_permission_api_pairs":up,
                "missing_permission_api_pairs":down}
    return out

def main():
    parser=argparse.ArgumentParser(description="PermissionBandReceipt: offline evidence review.")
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
