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
    from fractions import Fraction
    fields(data,"schema minimum_pairs minimum_kappa_percent studies")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    floor,limit=data["minimum_pairs"],data["minimum_kappa_percent"]
    if type(floor) is not int or not 1<=floor<=1000000 or type(limit) is not int or not -100<=limit<=100: raise ValueError("Invalid evaluation thresholds")
    result={}
    for x in collection(data["studies"]):
        fields(x,"study reviewer_a reviewer_b assigned pairs")
        k=word(x["study"])
        a,b=word(x["reviewer_a"]),word(x["reviewer_b"])
        assigned=x["assigned"]; matrix=x["pairs"]
        if k in result or type(assigned) is not int or not 1<=assigned<=10**9: raise ValueError("Invalid study")
        if not isinstance(matrix,list) or len(matrix)!=2 or any(not isinstance(row,list) or len(row)!=2 for row in matrix): raise ValueError("Expected a 2-by-2 matrix")
        pp,pn=matrix[0]; np,nn=matrix[1]
        if any(type(v) is not int or not 0<=v<=assigned for v in (pp,pn,np,nn)): raise ValueError("Invalid matrix counts")
        n=pp+pn+np+nn
        if n>assigned: raise ValueError("Paired observations exceed enrollment")
        faults=[]
        if a==b: faults.append("same_reviewer")
        if n<assigned: faults.append("unpaired_cases")
        if n<floor: faults.append("sample_below_floor")
        agreement=Fraction(pp+nn,n) if n else None
        expected=(Fraction((pp+pn)*(pp+np)+(np+nn)*(pn+nn),n*n) if n else None)
        kappa=(agreement-expected)/(1-expected) if n and expected!=1 else None
        if kappa is None: faults.append("kappa_undefined")
        elif kappa*100<limit: faults.append("agreement_below_policy")
        result[k]={"state":"review" if faults else "ready","issues":faults,"paired":n,"unpaired":assigned-n,"agreements":pp+nn,"agreement_fraction":str(agreement) if agreement is not None else None,"kappa_fraction":str(kappa) if kappa is not None else None}
    return result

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
