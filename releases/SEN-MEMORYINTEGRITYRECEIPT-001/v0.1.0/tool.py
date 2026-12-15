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
    fields(data,"schema devices")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    def service_set(values):
        if values is None: return None
        if not isinstance(values,list) or len(values)>256 or any(type(x) is not int or not 0<=x<=65535 for x in values):
            raise ValueError("Invalid service array")
        result=set(values)
        if len(result)!=len(values) or (0 in result and len(result)!=1):
            raise ValueError("Ambiguous service array")
        return result
    out={}
    for r in collection(data["devices"]):
        fields(r,"id VirtualizationBasedSecurityStatus SecurityServicesConfigured SecurityServicesRunning")
        k=word(r["id"]); state=r["VirtualizationBasedSecurityStatus"]
        if k in out or (state is not None and (type(state) is not int or not 0<=state<=65535)):
            raise ValueError("Invalid device or VBS declaration")
        config=service_set(r["SecurityServicesConfigured"]); running=service_set(r["SecurityServicesRunning"])
        issues=[]
        lookup={0:"vbs_not_enabled",1:"vbs_enabled_not_running",2:"vbs_running"}
        vbs=lookup.get(state,"vbs_unknown")
        if vbs!="vbs_running": issues.append(vbs)
        if config is None: issues.append("configuration_receipt_unknown")
        elif 2 not in config: issues.append("memory_integrity_not_configured")
        if running is None: issues.append("running_receipt_unknown")
        elif 2 not in running: issues.append("memory_integrity_not_running")
        if running is not None and 2 in running and state in (0,1):
            issues.append("running_receipts_inconsistent")
        out[k]={"state":"review" if issues else "ready","issues":issues,"vbs_status":vbs}
    return out

def main():
    parser=argparse.ArgumentParser(description="MemoryIntegrityReceipt: offline evidence review.")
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
