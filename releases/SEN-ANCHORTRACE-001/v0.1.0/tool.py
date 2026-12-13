# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Verify ordered assessment evidence metadata against a separate checkpoint."""
import argparse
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

HASH=r"[0-9a-f]{64}"
def schema(x):
    if type(x) is not int or x!=1:
        raise ValueError("Expected schema 1")
def bounded(n,lo,hi):
    if type(n) is not int or not lo<=n<=hi:
        raise ValueError("Invalid bounded integer")
    return n
def derive(data):
    fields(data,"schema collection entries")
    schema(data["schema"])
    collection=word(data["collection"])
    entries=data["entries"]
    if not isinstance(entries,list) or not 1<=len(entries)<=50000:
        raise ValueError("Expected 1 to 50000 evidence entries")
    head=sha256(b"AnchorTrace v1 collection\0"+collection.encode("ascii")).digest()
    seen=set()
    for index,row in enumerate(entries,1):
        fields(row,"position id sha256")
        if bounded(row["position"],1,50000)!=index:
            raise ValueError("Evidence positions must be consecutive in physical input order")
        uid=word(row["id"])
        if uid in seen:
            raise ValueError("Duplicate evidence ID")
        seen.add(uid)
        content=bytes.fromhex(word(row["sha256"],HASH))
        name=uid.encode("ascii")
        head=sha256(b"AnchorTrace v1 row\0"+head+index.to_bytes(8,"big")+bytes((len(name),))+name+content).digest()
    return {"schema":1,"collection":collection,"count":len(entries),"head_sha256":head.hex()}
def verify(actual,checkpoint):
    fields(checkpoint,"schema collection count head_sha256")
    schema(checkpoint["schema"])
    word(checkpoint["collection"])
    bounded(checkpoint["count"],1,50000)
    word(checkpoint["head_sha256"],HASH)
    findings=[]
    if checkpoint["collection"]!=actual["collection"]:
        findings.append("collection_mismatch")
    if checkpoint["count"]!=actual["count"]:
        findings.append("count_mismatch")
    if checkpoint["head_sha256"]!=actual["head_sha256"]:
        findings.append("chain_digest_mismatch")
    return {"schema":1,"status":"review" if findings else "match","findings":findings,
            "observed_count":actual["count"]}
def main():
    print(CREDIT,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="mode",required=True)
    creator=sub.add_parser("checkpoint",help="derive a checkpoint from a trusted snapshot")
    creator.add_argument("manifest",type=Path)
    checker=sub.add_parser("verify",help="compare a manifest with an authenticated checkpoint")
    checker.add_argument("manifest",type=Path)
    checker.add_argument("anchor",type=Path)
    args=p.parse_args()
    try:
        manifest,sha=read(args.manifest)
        result=derive(manifest)
        if args.mode=="verify":
            anchor,ah=read(args.anchor)
            result=verify(result,anchor)
            result["input_sha256"]={"manifest":sha,"anchor":ah}
    except (OSError,ValueError,RecursionError) as e:
        print("AnchorTrace input rejected: "+(str(e) if type(e) is ValueError else type(e).__name__),file=sys.stderr)
        return 2
    print(json.dumps(result,indent=2,sort_keys=True))
    return int(result.get("status")=="review")
if __name__=="__main__":
    sys.exit(main())
