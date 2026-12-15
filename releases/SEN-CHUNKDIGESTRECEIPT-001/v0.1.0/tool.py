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
    from hashlib import new
    fields(data,"schema vectors")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    out={}; total=0
    for r in collection(data["vectors"]):
        fields(r,"id algorithm chunks_hex expected_hex")
        identity=word(r["id"])
        alg=word(r["algorithm"])
        if identity in out or alg not in ("sha256","sha384","sha512"): raise ValueError("Invalid vector")
        stream=new(alg); whole=bytearray()
        for chunk in collection(r["chunks_hex"]):
            if not isinstance(chunk,str) or not re.fullmatch(r"(?:[0-9a-f]{2})*",chunk):
                raise ValueError("Invalid hex chunk")
            total+=len(chunk)//2
            if total>4*1024*1024: raise ValueError("Total vector data exceeds limit")
            b=bytes.fromhex(chunk); stream.update(b); whole.extend(b)
        expected=word(r["expected_hex"],"[0-9a-f]{"+str(2*stream.digest_size)+"}")
        actual=stream.hexdigest()
        issues=[]
        if actual!=expected: issues.append("expected_digest_mismatch")
        if new(alg,whole).hexdigest()!=actual: issues.append("stream_and_whole_differ")
        out[identity]={"state":"review" if issues else "ready","issues":issues,
                       "bytes_hashed":len(whole),"chunks":len(r["chunks_hex"])}
    return out

def main():
    parser=argparse.ArgumentParser(description="Compare SHA-2 test-vector receipt expectations against supplied byte chunks.")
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
