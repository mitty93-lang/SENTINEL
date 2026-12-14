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
    fields(data,"pod replicas budget_millicores budget_memory_bytes")
    def number(n,lo,hi):
        if type(n) is not int or not lo<=n<=hi: raise ValueError("Invalid count")
        return n
    r=number(data["replicas"],1,1000000)
    cpu=number(data["budget_millicores"],0,10**18); mem=number(data["budget_memory_bytes"],0,10**18)
    pod=data["pod"]
    if not isinstance(pod,dict) or pod.get("kind")!="Pod" or pod.get("apiVersion")!="v1": raise ValueError("Expected v1 Pod")
    spec=pod.get("spec")
    if not isinstance(spec,dict) or "resources" in spec or spec.get("ephemeralContainers"): raise ValueError("Unsupported Pod-level resources or ephemeral containers")
    def request(v):
        if not isinstance(v,dict) or not {"cpu","memory"}<=v.keys(): raise ValueError("Explicit CPU and memory required")
        a=word(v["cpu"],r"[0-9]{1,10}m?")
        b=word(v["memory"],r"[0-9]{1,10}(?:Ki|Mi|Gi)?")
        p=int(a[:-1]) if a.endswith("m") else int(a)*1000
        n=int(b[:-2])*(1024**{"Ki":1,"Mi":2,"Gi":3}[b[-2:]]) if b[-2:] in ("Ki","Mi","Gi") else int(b)
        return p,n
    def row(c):
        if not isinstance(c,dict) or "restartPolicy" in c: raise ValueError("Container restart-policy variants unsupported")
        x=c.get("resources")
        if not isinstance(x,dict): raise ValueError("Missing requests")
        return request(x.get("requests"))
    apps=[row(c) for c in collection(spec.get("containers"))]
    ini=spec.get("initContainers",[])
    if not isinstance(ini,list) or len(ini)>20000: raise ValueError("Invalid init array")
    inits=[row(x) for x in ini]
    overhead=request(spec["overhead"]) if "overhead" in spec else (0,0)
    effective=[max(sum(x[i] for x in apps),max((x[i] for x in inits),default=0))+overhead[i] for i in range(2)]
    projected=[r*n for n in effective]
    issues=[]
    if projected[0]>cpu: issues.append("cpu_budget_exceeded")
    if projected[1]>mem: issues.append("memory_budget_exceeded")
    return {"projection":{"state":"review" if issues else "ready","issues":issues,"millicores_per_pod":effective[0],"memory_bytes_per_pod":effective[1],"projected_millicores":projected[0],"projected_memory_bytes":projected[1]}}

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
