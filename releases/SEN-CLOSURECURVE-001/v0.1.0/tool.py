# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Estimate closure times from aggregated completed and censored case counts."""
import argparse
from fractions import Fraction
from hashlib import sha256
import json
import os
from pathlib import Path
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

def integer(value,low,high):
    if type(value) is not int or not low<=value<=high:
        raise ValueError("Integer outside allowed range")
    return value

def audit(packet):
    fields(packet,"schema horizons durations")
    integer(packet["schema"],1,1)
    horizons=packet["horizons"]
    if not isinstance(horizons,list) or not 1<=len(horizons)<=50:
        raise ValueError("Expected 1 to 50 requested day horizons")
    horizons=[integer(x,0,3660) for x in horizons]
    if len(set(horizons))!=len(horizons):
        raise ValueError("Duplicate horizon")
    source=packet["durations"]
    if not isinstance(source,list) or not 1<=len(source)<=3661:
        raise ValueError("Expected 1 to 3661 duration rows")
    matrix={}
    for row in source:
        fields(row,"day closed censored")
        day=integer(row["day"],0,3660)
        a,b=integer(row["closed"],0,100000),integer(row["censored"],0,100000)
        if day in matrix or not a+b:
            raise ValueError("Duplicate or empty duration row")
        matrix[day]=(a,b)
    total=sum(a+b for a,b in matrix.values())
    integer(total,1,100000)
    risk=total
    survival=Fraction(1)
    median=None
    series={}
    final_day=max(matrix)
    for day in sorted(set(matrix)|set(horizons)):
        if day>final_day:
            series[day]={"day":day,"estimated_closed_fraction":None,"status":"past_observed_support"}
            continue
        closed,censored=matrix.get(day,(0,0))
        if closed:
            survival*=Fraction(risk-closed,risk)
            if median is None and survival<=Fraction(1,2):
                median=day
        series[day]={"day":day,"estimated_closed_fraction":round(float(1-survival),8),"status":"estimated"}
        risk-=closed+censored
    return {"schema":1,"model":"kaplan-meier","cohort":{"cases":total,
              "closed":sum(a for a,b in matrix.values()),"censored":sum(b for a,b in matrix.values())},
            "median_closure_day":median,"horizons":[series[d] for d in sorted(horizons)]}

def main():
    print(CREDIT,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("packet",type=Path)
    args=p.parse_args()
    try:
        packet,digest=read(args.packet)
        result=audit(packet)
    except (OSError,ValueError,RecursionError) as e:
        print("ClosureCurve input rejected: "+(str(e) if type(e) is ValueError else type(e).__name__),file=sys.stderr)
        return 2
    result["input_sha256"]=digest
    print(json.dumps(result,indent=2,sort_keys=True))
    return 0
if __name__=="__main__":
    sys.exit(main())
