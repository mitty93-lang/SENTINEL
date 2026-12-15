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
    import base64, hashlib, hmac
    fields(data,"assets")
    def b64(s,maximum):
        if not isinstance(s,str) or len(s)>maximum: raise ValueError("Invalid base64 length")
        raw=base64.b64decode(s,validate=True)
        if base64.b64encode(raw).decode()!=s: raise ValueError("Noncanonical base64")
        return raw
    out={}
    for row in collection(data["assets"]):
        fields(row,"label integrity payload_base64")
        label=word(row["label"])
        token=word(row["integrity"],r"sha(?:256|384|512)-[A-Za-z0-9+/=]{1,88}")
        alg,d=token.split("-",1)
        expected=b64(d,88)
        if label in out or len(expected)!={"sha256":32,"sha384":48,"sha512":64}[alg]: raise ValueError("Duplicate asset or wrong digest size")
        data_bytes=b64(row["payload_base64"],4*1024*1024)
        result=hmac.compare_digest(hashlib.new(alg,data_bytes).digest(),expected)
        out[label]={"state":"ready" if result else "review","issues":[] if result else ["digest_mismatch"],"algorithm":alg,"checked_bytes":len(data_bytes)}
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
