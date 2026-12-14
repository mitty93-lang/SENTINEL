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
    def obj(value):
        if not isinstance(value,dict): raise ValueError("Expected object")
        return value
    if obj(data).get("kind")!="Pod" or data.get("apiVersion")!="v1": raise ValueError("Expected one authored v1 Pod")
    spec=obj(data.get("spec"))
    if obj(spec.get("os",{})).get("name","linux")!="linux": raise ValueError("Only Linux declarations supported")
    pod=obj(spec.get("securityContext",{}))
    out={}
    for group in ("containers","initContainers","ephemeralContainers"):
        items=spec.get(group,[])
        if not isinstance(items,list) or len(items)>500 or group=="containers" and not items: raise ValueError("Invalid container list")
        for raw in items:
            r=obj(raw); name=word(r.get("name"),r"[a-z0-9][a-z0-9-]{0,62}")
            if name in out: raise ValueError("Duplicate container name")
            sc=obj(r.get("securityContext",{}))
            caps=obj(sc.get("capabilities",{}))
            add,drop=caps.get("add",[]),caps.get("drop",[])
            if not isinstance(add,list) or not isinstance(drop,list) or any(not isinstance(x,str) for x in add+drop): raise ValueError("Invalid capability lists")
            issues=[]
            if sc.get("allowPrivilegeEscalation") is not False: issues.append("allow_privilege_escalation_not_false")
            if sc.get("runAsNonRoot",pod.get("runAsNonRoot")) is not True: issues.append("non_root_not_required")
            user=sc.get("runAsUser",pod.get("runAsUser"))
            if user is not None and (type(user) is not int or user<=0): issues.append("non_positive_user")
            sec=obj(sc.get("seccompProfile",pod.get("seccompProfile",{})))
            if sec.get("type") not in ("RuntimeDefault","Localhost"): issues.append("restricted_seccomp_missing")
            if "ALL" not in drop: issues.append("drop_all_not_set")
            if any(x!="NET_BIND_SERVICE" for x in add): issues.append("capability_add_not_in_subset")
            if sc.get("privileged") not in (None,False): issues.append("privileged_not_disabled")
            out[name]={"state":"review" if issues else "ready","container_group":group,"issues":issues}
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
