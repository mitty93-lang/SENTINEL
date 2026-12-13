# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Audit a saved flat Python component SBOM against owner-approved artifact pins."""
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

NAME=r"[a-zA-Z0-9](?:[a-zA-Z0-9_.-]{0,126}[a-zA-Z0-9])?"
VERSION=r"[a-zA-Z0-9][a-zA-Z0-9_.+!-]{0,95}"
HASH=r"[0-9a-f]{64}"
def canonical(x):
    return re.sub(r"[-_.]+","-",word(x,NAME)).lower()
def entries(value,limit=20000):
    if not isinstance(value,list) or len(value)>limit:
        raise ValueError("Invalid list length")
    return value

def compare(policy,sbom):
    fields(policy,"schema pins")
    if type(policy["schema"]) is not int or policy["schema"]!=1:
        raise ValueError("Expected pin schema 1")
    approved={}
    for p in entries(policy["pins"]):
        fields(p,"name version sha256")
        name,version=canonical(p["name"]),word(p["version"],VERSION)
        hashes={word(x,HASH) for x in entries(p["sha256"],128)}
        if name in approved or not hashes or len(hashes)!=len(p["sha256"]):
            raise ValueError("Repeated package pin or invalid digest allowlist")
        approved[name]=version,hashes
    if not isinstance(sbom,dict) or sbom.get("bomFormat")!="CycloneDX" or sbom.get("specVersion") not in ("1.5","1.6"):
        raise ValueError("Expected CycloneDX JSON 1.5 or 1.6")
    observed={}
    for c in entries(sbom.get("components")):
        if not isinstance(c,dict) or c.get("type")!="library" or "components" in c:
            raise ValueError("Expected flat library components")
        name,version=canonical(c.get("name")),word(c.get("version"),VERSION)
        purl=c.get("purl")
        match=re.fullmatch(r"pkg:pypi/("+NAME+r")@("+VERSION+r")",purl) if isinstance(purl,str) else None
        if not match or canonical(match[1])!=name or match[2]!=version:
            raise ValueError("Expected an unqualified PyPI package URL matching name and version")
        if name in observed:
            raise ValueError("Repeated normalized SBOM package")
        actual=set()
        for h in entries(c.get("hashes",[]),128):
            fields(h,"alg content")
            if h["alg"]=="SHA-256":
                digest=word(h["content"],HASH)
                if digest in actual:
                    raise ValueError("Repeated SHA-256 digest")
                actual.add(digest)
        observed[name]=version,actual
    if not approved and not observed:
        raise ValueError("Empty inventory without approved or observed components")
    out=[]
    for name in sorted(approved.keys()|observed.keys()):
        a,o=approved.get(name),observed.get(name)
        if a is None:reason="not_approved"
        elif o is None:reason="missing_component"
        elif a[0]!=o[0]:reason="version_differs"
        elif not o[1]:reason="missing_sha256"
        elif not o[1]<=a[1]:reason="unapproved_sha256"
        else:reason="match"
        out.append({"name":name,"approved_version":a[0] if a else None,"observed_version":o[0] if o else None,
                    "status":reason})
    return {"schema":1,"status":"review" if any(x["status"]!="match" for x in out) else "match","components":out}

def main():
    print(CREDIT,file=sys.stderr)
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pins",type=Path)
    parser.add_argument("sbom",type=Path)
    args=parser.parse_args()
    try:
        pins,p=read(args.pins)
        sbom,s=read(args.sbom)
        report=compare(pins,sbom)
    except (OSError,ValueError,RecursionError) as e:
        print("LockRelay input rejected: "+(str(e) if type(e) is ValueError else type(e).__name__),file=sys.stderr)
        return 2
    report["input_sha256"]={"pins":p,"sbom":s}
    print(json.dumps(report,indent=2,sort_keys=True))
    return int(report["status"]=="review")
if __name__=="__main__":
    sys.exit(main())
