# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Review direct hashlib declarations in authorized Python source without importing it."""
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

import ast
LIMIT=1024*1024
WEAK={"md4","md5","sha","sha1"}
CHECKED=WEAK|{"new","file_digest","sha224","sha256","sha384","sha512","sha3_224","sha3_256","sha3_384","sha3_512","shake_128","shake_256","blake2b","blake2s"}

def load_source(path):
    fd=os.open(path,os.O_RDONLY|getattr(os,"O_NONBLOCK",0)|getattr(os,"O_BINARY",0))
    with os.fdopen(fd,"rb") as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
            raise ValueError("Expected regular source file")
        raw=stream.read(LIMIT+1)
    if len(raw)>LIMIT:
        raise ValueError("Source exceeds 1 MiB")
    return raw.decode("utf-8-sig"),sha256(raw).hexdigest()

def review(source):
    module=ast.parse(source); top=set(module.body)
    bindings=Counter(); imports={}
    nodes=list(ast.walk(module))
    if len(nodes)>100000:
        raise ValueError("Source exceeds supported syntax node budget")
    for n in nodes:
        if isinstance(n,(ast.Import,ast.ImportFrom)):
            for a in n.names:
                alias=a.asname or a.name.split(".")[0]
                bindings[alias]+=1
                if n not in top:
                    continue
                if isinstance(n,ast.Import) and a.name=="hashlib":
                    imports[alias]="module"
                if isinstance(n,ast.ImportFrom) and n.module=="hashlib" and not n.level and a.name in CHECKED:
                    imports[alias]=a.name
        elif isinstance(n,ast.Name) and isinstance(n.ctx,(ast.Store,ast.Del)):
            bindings[n.id]+=1
        elif isinstance(n,ast.arg):
            bindings[n.arg]+=1
        elif isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef)):
            bindings[n.name]+=1
        elif isinstance(n,ast.ExceptHandler) and n.name:
            bindings[n.name]+=1
        elif isinstance(n,(ast.MatchAs,ast.MatchStar)) and n.name:
            bindings[n.name]+=1
        elif isinstance(n,ast.MatchMapping) and n.rest:
            bindings[n.rest]+=1
    findings=[]
    for n in nodes:
        if not isinstance(n,ast.Call):
            continue
        f=n.func
        if isinstance(f,ast.Attribute) and isinstance(f.value,ast.Name) and imports.get(f.value.id)=="module" and f.attr in CHECKED:
            name=f.value.id; operation=f.attr
        elif isinstance(f,ast.Name) and imports.get(f.id) in CHECKED:
            name=f.id; operation=imports[f.id]
        else:
            continue
        algorithm=operation
        flag=next((v.value for v in n.keywords if v.arg=="usedforsecurity"),None)
        state="review-binding" if bindings[name]!=1 else "matches-policy"
        if state=="matches-policy" and operation in ("new","file_digest"):
            index=0 if operation=="new" else 1
            mode=next((v.value for v in n.keywords if v.arg==("name" if operation=="new" else "digest")),None)
            if mode is None and len(n.args)>index:
                mode=n.args[index]
            if isinstance(mode,ast.Constant) and isinstance(mode.value,str) and mode.value.lower().replace("-","") in CHECKED-{"new","file_digest"}:
                algorithm=mode.value.lower().replace("-","")
            else:
                state="review-algorithm"
                algorithm=None
        if state=="matches-policy" and algorithm in WEAK:
            explicit=isinstance(flag,ast.Constant) and flag.value is False and operation!="file_digest" and all(v.arg is not None for v in n.keywords)
            state="declared-nonsecurity" if explicit else "legacy-digest-review"
        findings.append(dict(line=n.lineno,column=n.col_offset,operation=operation,algorithm=algorithm,state=state))
    findings.sort(key=lambda x:(x["line"],x["column"]))
    return dict(calls=findings,examined=len(findings),needs_review=sum(x["state"].startswith("review-") or x["state"]=="legacy-digest-review" for x in findings))
def main():
    p=argparse.ArgumentParser(description=__doc__,epilog=CREDIT)
    p.add_argument("source",type=Path); a=p.parse_args()
    print(CREDIT,file=sys.stderr)
    try:
        source,digest=load_source(a.source); out=review(source)
    except (OSError,ValueError,SyntaxError,RecursionError):
        print("Invalid or unsupported Python source.",file=sys.stderr)
        return 2
    out["input_sha256"]=digest
    out["coverage"]="reviewed" if out["examined"] else "no-direct-recognized-calls"
    print(json.dumps(out,sort_keys=True,indent=2))
    return int(bool(out["needs_review"]) or out["examined"]==0)
if __name__=="__main__":
    sys.exit(main())
