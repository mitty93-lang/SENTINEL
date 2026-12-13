# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Summarize anonymous one-time awareness assessment counts."""
import argparse
from math import sqrt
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

def integer(x,minimum,maximum):
    if type(x) is not int or not minimum<=x<=maximum:
        raise ValueError("Invalid bounded integer")
    return x

def wilson(success,n):
    z=1.959963984540054
    p=success/n
    zz=z*z
    den=1+zz/n
    c=(p+zz/(2*n))/den
    d=z*sqrt((p*(1-p)+zz/(4*n))/n)/den
    return max(0,c-d),min(1,c+d)

def audit(data):
    fields(data,"schema min_answered max_skipped_bp goal_bp topics")
    integer(data["schema"],1,1)
    floor=integer(data["min_answered"],10,10000)
    skip=integer(data["max_skipped_bp"],0,10000)
    goal=integer(data["goal_bp"],1,9999)
    topics=data["topics"]
    if not isinstance(topics,list) or not 1<=len(topics)<=2000:
        raise ValueError("Expected 1 to 2000 question totals")
    seen=set()
    output=[]
    for row in topics:
        fields(row,"id correct incorrect skipped")
        key=word(row["id"])
        if key in seen:
            raise ValueError("Repeated question identifier")
        seen.add(key)
        a,b,c=[integer(row[k],0,1000000) for k in ("correct","incorrect","skipped")]
        n=a+b
        total=n+c
        if n<floor:
            output.append({"id":key,"status":"insufficient_answers","interval":None})
            continue
        if c*10000>skip*total:
            output.append({"id":key,"status":"high_skip_rate","interval":None})
            continue
        lower,upper=wilson(a,n)
        if lower>=goal/10000:status="above_goal"
        elif upper<goal/10000:status="below_goal"
        else:status="uncertain"
        output.append({"id":key,"status":status,"estimate":round(a/n,8),
                       "interval":[round(lower,8),round(upper,8)]})
    return {"schema":1,"confidence":.95,"goal_bp":goal,"topics":sorted(output,key=lambda r:r["id"])}

def main():
    print(CREDIT,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("packet",type=Path)
    args=p.parse_args()
    try:
        data,digest=read(args.packet)
        report=audit(data)
    except (OSError,ValueError,RecursionError) as e:
        print("TopicSignal input rejected: "+(str(e) if type(e) is ValueError else type(e).__name__),file=sys.stderr)
        return 2
    report["input_sha256"]=digest
    print(json.dumps(report,indent=2,sort_keys=True))
    return 0
if __name__=="__main__":
    sys.exit(main())
