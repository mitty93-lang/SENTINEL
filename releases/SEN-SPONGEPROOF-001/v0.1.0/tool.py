# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Check SHA-3 and SHAKE runtime against public byte-oriented known answers."""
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

import hashlib
ALGORITHMS={"sha3_224":28,"sha3_256":32,"sha3_384":48,"sha3_512":64,"shake_128":None,"shake_256":None}
CHUNKS=(1,17,136,1024)

def check(data):
    fields(data,"schema vectors")
    if type(data["schema"]) is not int or data["schema"]!=1:
        raise ValueError("Expected schema 1")
    v=data["vectors"]
    if not isinstance(v,list) or not 1<=len(v)<=512:
        raise ValueError("Expected 1–512 vectors")
    seen=set(); report=[]
    for row in v:
        fields(row,"id algorithm input_hex output_bytes expected_hex")
        uid=word(row["id"]); alg=word(row["algorithm"]); n=row["output_bytes"]
        if uid in seen or alg not in ALGORITHMS or type(n) is not int or not 1<=n<=4096:
            raise ValueError("Duplicate vector or invalid algorithm or output length")
        seen.add(uid)
        if ALGORITHMS[alg] is not None and n!=ALGORITHMS[alg]:
            raise ValueError("Incorrect fixed output length")
        if not isinstance(row["input_hex"],str) or len(row["input_hex"])>131072 or not re.fullmatch(r"(?:[0-9a-f]{2})*",row["input_hex"]):
            raise ValueError("Invalid input hex")
        want=word(row["expected_hex"],rf"[0-9a-f]{{{n*2}}}")
        source=bytes.fromhex(row["input_hex"])
        xof=ALGORITHMS[alg] is None
        def digest(engine):
            return engine.hexdigest(n) if xof else engine.hexdigest()
        actual=digest(hashlib.new(alg,source))
        streamed={}
        for step in CHUNKS:
            engine=hashlib.new(alg)
            for i in range(0,len(source),step):
                engine.update(source[i:i+step])
            streamed[str(step)]=digest(engine)==want
        prefix_matched=None
        if xof:
            prefix_matched=hashlib.new(alg,source).hexdigest(n+16).startswith(want)
        correct=actual==want and all(streamed.values()) and prefix_matched is not False
        report.append(dict(id=uid,algorithm=alg,input_bytes=len(source),output_bytes=n,
                           one_shot=actual==want,chunked=streamed,xof_prefix=prefix_matched,
                           passed=correct))
    selected=sorted({r["algorithm"] for r in report})
    return {"checks":sorted(report,key=lambda r:r["id"]),"passed":sum(r["passed"] for r in report),
            "failed":sum(not r["passed"] for r in report),"algorithms":selected,
            "unrepresented":sorted(set(ALGORITHMS)-set(selected))}

def main():
    p=argparse.ArgumentParser(description=__doc__,epilog=CREDIT)
    p.add_argument("vectors",nargs="?",type=Path,default=Path(__file__).with_name("vectors.json"))
    a=p.parse_args()
    print(CREDIT,file=sys.stderr)
    try:
        data,digest=read(a.vectors); result=check(data)
    except (ValueError,OSError,RecursionError) as exc:
        print(f"Invalid vectors or unavailable runtime: {exc}",file=sys.stderr)
        return 2
    result["vector_sha256"]=digest
    print(json.dumps(result,sort_keys=True,indent=2))
    return int(bool(result["failed"]))

if __name__=="__main__":
    sys.exit(main())
