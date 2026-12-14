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
    import base64
    fields(data,"before after minimum_overlap")
    floor=data["minimum_overlap"]
    if type(floor) is not int or not 0<=floor<=500: raise ValueError("Invalid overlap policy")
    def integer(s,size):
        s=word(s,r"[A-Za-z0-9_-]{1,%d}"%size)
        raw=base64.urlsafe_b64decode(s+"="*(-len(s)%4))
        if not raw or raw[0]==0 or base64.urlsafe_b64encode(raw).decode().rstrip("=")!=s: raise ValueError("Noncanonical JWK integer")
        return int.from_bytes(raw,"big")
    def read(raw):
        fields(raw,"keys")
        keys=collection(raw["keys"])
        if len(keys)>500: raise ValueError("Too many keys")
        out={}
        for k in keys:
            if not isinstance(k,dict) or not {"kid","kty","n","e"}<=k.keys() or not k.keys()<={"kid","kty","n","e","alg","use"}: raise ValueError("Expected minimal public RSA material")
            ident=word(k["kid"],r"[A-Za-z0-9._-]{1,128}")
            if ident in out or k["kty"]!="RSA" or k.get("use","sig")!="sig": raise ValueError("Duplicate or unsupported public key")
            if "alg" in k and k["alg"] not in ("RS256","RS384","RS512","PS256","PS384","PS512"): raise ValueError("Unsupported signature algorithm label")
            n,e=integer(k["n"],2048),integer(k["e"],8)
            if n.bit_length()<2048 or n%2==0 or e<3 or e%2==0: raise ValueError("Invalid public RSA form")
            msg=json.dumps({p:k[p] for p in ("e","kty","n")},sort_keys=True,separators=(",",":")).encode()
            out[ident]=base64.urlsafe_b64encode(sha256(msg).digest()).decode().rstrip("=")
        return out
    before,after=read(data["before"]),read(data["after"])
    overlap=len(set(before.values())&set(after.values()))
    reused=sorted(k for k in before.keys()&after.keys() if before[k]!=after[k])
    issues=[]
    if reused: issues.append("kid_reused_for_changed_material")
    if overlap<floor: issues.append("public_key_overlap_insufficient")
    return {"transition":{"state":"review" if issues else "ready","issues":issues,"distinct_public_key_overlap":overlap,"reused_kids":reused,"added_kids":sorted(after.keys()-before.keys()),"retired_kids":sorted(before.keys()-after.keys())}}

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
