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
    fields(data,"manifest blobs")
    m=data["manifest"]
    if not isinstance(m,dict) or m.get("schemaVersion")!=2 or m.get("mediaType")!="application/vnd.oci.image.manifest.v1+json": raise ValueError("Expected OCI image manifest")
    layers=m.get("layers")
    if not isinstance(layers,list) or len(layers)>500: raise ValueError("Invalid layer list")
    refs={}
    for d in [m.get("config"),*layers]:
        if not isinstance(d,dict): raise ValueError("Invalid descriptor")
        k=word(d.get("digest"),r"sha256:[0-9a-f]{64}")
        n=d.get("size"); media=word(d.get("mediaType"),r"[a-zA-Z0-9./+-]{1,256}")
        if type(n) is not int or not 0<=n<=2**63-1: raise ValueError("Invalid descriptor size")
        if k in refs and refs[k]!=(n,media): raise ValueError("Conflicting descriptors")
        refs[k]=(n,media)
    blobs=data["blobs"]
    if not isinstance(blobs,dict) or len(blobs)>501 or not blobs.keys()<=refs.keys(): raise ValueError("Unexpected blob key")
    out={}
    for k,(n,media) in refs.items():
        issues=[]; actual=None
        if k not in blobs: issues.append("blob_missing")
        else:
            s=blobs[k]
            if not isinstance(s,str) or len(s)>8*1024*1024: raise ValueError("Invalid base64 blob")
            b=base64.b64decode(s,validate=True)
            actual=len(b)
            if actual!=n: issues.append("size_mismatch")
            if "sha256:"+sha256(b).hexdigest()!=k: issues.append("digest_mismatch")
        out[k]={"state":"review" if issues else "ready","issues":issues,"expected_bytes":n,"actual_bytes":actual,"media_type":media}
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
