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
    fields(data,"schema minimum_pairs minimum_quadratic_percent labels studies")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    floor,threshold=data["minimum_pairs"],data["minimum_quadratic_percent"]
    if type(floor) is not int or not 1<=floor<=10**6 or type(threshold) is not int or not -100<=threshold<=100: raise ValueError("Invalid review policy")
    labels=[word(x) for x in collection(data["labels"])]
    q=len(labels)
    if not 3<=q<=12 or len(set(labels))!=q: raise ValueError("Supply 3–12 ordered distinct categories")
    studies=collection(data["studies"])
    if len(studies)*q*q>200000: raise ValueError("Too many rating cells")
    out={}
    for r in studies:
        fields(r,"study reviewer_a reviewer_b assigned matrix")
        k=word(r["study"]); a,b=word(r["reviewer_a"]),word(r["reviewer_b"])
        assigned=r["assigned"]; m=r["matrix"]
        if k in out or type(assigned) is not int or not 1<=assigned<=10**9: raise ValueError("Invalid study or sample size")
        if not isinstance(m,list) or len(m)!=q or any(not isinstance(x,list) or len(x)!=q for x in m): raise ValueError("Rating matrix shape mismatch")
        if any(type(n) is not int or not 0<=n<=assigned for row in m for n in row): raise ValueError("Invalid cell count")
        row=[sum(x) for x in m]; col=[sum(x) for x in zip(*m)]; n=sum(row)
        if n>assigned: raise ValueError("Pairs exceed enrollment")
        observed=[0]*q; expected=[0]*q
        for i in range(q):
            for j in range(q):
                distance=abs(i-j)
                observed[distance]+=m[i][j]
                expected[distance]+=row[i]*col[j]
        scores={}
        for name,power in (("linear",1),("quadratic",2)):
            x=sum(d**power*observed[d] for d in range(1,q))
            y=sum(d**power*expected[d] for d in range(1,q))
            scores[name]=1-Fraction(n*x,y) if y else None
        issues=[]
        if a==b: issues.append("same_reviewer")
        if n<assigned: issues.append("unpaired_cases")
        if n<floor: issues.append("below_sample_floor")
        quadratic=scores["quadratic"]
        if quadratic is None: issues.append("weighted_kappa_undefined")
        elif 100*quadratic<threshold: issues.append("weighted_agreement_below_policy")
        out[k]={"state":"review" if issues else "ready","issues":issues,"ordered_labels":labels,"paired":n,"unpaired":assigned-n,"distance_counts":observed,"agreement_fraction":str(Fraction(observed[0],n)) if n else None,"weighted_kappa_fraction":{p:str(v) if v is not None else None for p,v in scores.items()}}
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
