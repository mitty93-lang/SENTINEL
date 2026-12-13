# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Check model card metric claims against saved evaluation counts."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat
import sys
from fractions import Fraction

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

def integer(x,lo,hi):
    if type(x) is not int or not lo<=x<=hi:
        raise ValueError("Invalid bounded integer")
    return x
def listing(x):
    if not isinstance(x,list) or not 1<=len(x)<=20000:
        raise ValueError("Expected 1 to 20000 records")
    return x
def key(row):
    model=word(row["model_sha256"],r"[0-9a-f]{64}")
    cohort=word(row["cohort"])
    split=row["split"]
    if split not in ("training","validation","held-out"):
        raise ValueError("Unknown split")
    return model,cohort,split
def ppm(r):
    scaled=r*1000000
    return (2*scaled.numerator+scaled.denominator)//(2*scaled.denominator)
def audit(claims,evidence):
    for obj,col in ((claims,"claims"),(evidence,"evaluations")):
        fields(obj,"schema "+col)
        integer(obj["schema"],1,1)
    evaluations={}
    unique=set()
    for row in listing(evidence["evaluations"]):
        fields(row,"model_sha256 cohort split receipt tp tn fp fn")
        k=key(row)
        receipt=word(row["receipt"])
        if k in evaluations or receipt in unique:
            raise ValueError("Repeated evaluation or evidence receipt")
        unique.add(receipt)
        a,b,c,d=[integer(row[n],0,1000000000) for n in ("tp","tn","fp","fn")]
        if a+b+c+d==0:
            raise ValueError("Empty evaluation")
        evaluations[k]=(a,b,c,d,receipt)
    reviewed=[]
    seen=set()
    for row in listing(claims["claims"]):
        fields(row,"id model_sha256 cohort split metric value_ppm sample_size")
        cid=word(row["id"])
        k=key(row)
        metric=row["metric"]
        if cid in seen or metric not in ("accuracy","precision","recall","f1"):
            raise ValueError("Repeated claim or unknown metric")
        seen.add(cid)
        value=integer(row["value_ppm"],0,1000000)
        count=integer(row["sample_size"],1,4000000000)
        ev=evaluations.get(k)
        findings=[]
        observed=None
        receipt=None
        if ev is None:
            findings.append("matching_evaluation_missing")
        else:
            a,b,c,d,receipt=ev
            n=a+b+c+d
            if count!=n:
                findings.append("sample_size_mismatch")
            num,den={"accuracy":(a+b,n),"precision":(a,a+c),"recall":(a,a+d),"f1":(2*a,2*a+c+d)}[metric]
            if not den:
                findings.append("metric_undefined")
            else:
                observed=ppm(Fraction(num,den))
                if observed!=value:
                    findings.append("claimed_value_mismatch")
        reviewed.append({"claim":cid,"observed_value_ppm":observed,"receipt":receipt,"findings":findings})
    return {"schema":1,"status":"review" if any(r["findings"] for r in reviewed) else "match",
            "claims":sorted(reviewed,key=lambda r:r["claim"])}
def main():
    print(CREDIT,file=sys.stderr)
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("claims",type=Path)
    parser.add_argument("evidence",type=Path)
    args=parser.parse_args()
    try:
        c,ch=read(args.claims)
        e,eh=read(args.evidence)
        result=audit(c,e)
    except (OSError,ValueError,RecursionError) as err:
        print("ClaimLedger rejected input: "+(str(err) if type(err) is ValueError else type(err).__name__),file=sys.stderr)
        return 2
    result["input_sha256"]={"claims":ch,"evidence":eh}
    print(json.dumps(result,indent=2,sort_keys=True))
    return int(result["status"]=="review")
if __name__=="__main__":
    sys.exit(main())
