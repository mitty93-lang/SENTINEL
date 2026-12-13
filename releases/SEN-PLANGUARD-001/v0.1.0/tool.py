# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Review saved Terraform RDS plan controls without applying changes."""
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

RELEVANT={"aws_db_instance","aws_rds_cluster"}
ACTIONS={("no-op",),("create",),("read",),("update",),("delete",),("delete","create"),("create","delete")}
COLS=("backup_retention_period","storage_encrypted","deletion_protection")
def obj(x,label):
    if not isinstance(x,dict):
        raise ValueError(f"Invalid {label}")
    return x

def review(data,minimum):
    data=obj(data,"Terraform plan")
    version=data.get("format_version")
    if not isinstance(version,str) or not re.fullmatch(r"1\.[0-9]+",version):
        raise ValueError("Expected Terraform plan JSON format major version 1")
    rows=data.get("resource_changes",[])
    if not isinstance(rows,list) or len(rows)>30000:
        raise ValueError("Invalid resource_changes")
    reports=[]
    for i,src in enumerate(rows):
        src=obj(src,"resource change")
        if src.get("mode")!="managed" or src.get("type") not in RELEVANT:
            continue
        change=obj(src.get("change"),"RDS change")
        actions=change.get("actions")
        if not isinstance(actions,list) or not all(isinstance(x,str) for x in actions) or tuple(actions) not in ACTIONS:
            raise ValueError("Unsupported RDS resource action pattern")
        warnings=[]
        if "delete" in actions:
            warnings.append("replacement" if "create" in actions else "deletion")
        if actions!=["delete"]:
            raw=change.get("after")
            obj(raw,"planned RDS values")
            unknown=obj(change.get("after_unknown",{}),"unknown RDS values")
            sensitive=obj(change.get("after_sensitive",{}),"sensitive RDS values")
            for field in COLS:
                if unknown.get(field) is True:
                    warnings.append(field+":unknown")
                    continue
                if sensitive.get(field) is True:
                    warnings.append(field+":sensitive")
                    continue
                value=raw.get(field)
                if value is None:
                    warnings.append(field+":missing")
                    continue
                if field=="backup_retention_period":
                    if type(value) is not int or not 0<=value<=35:
                        warnings.append(field+":invalid")
                    elif value<minimum:
                        warnings.append(field+":below-minimum")
                elif type(value) is not bool:
                    warnings.append(field+":invalid")
                elif not value:
                    warnings.append(field+":disabled")
        reports.append(dict(index=i,type=src["type"],actions=actions,findings=warnings))
    return {"records":reports,"examined":len(reports),"needs_review":sum(bool(x["findings"]) for x in reports),
            "coverage":"reviewed" if reports else "no-managed-rds-declarations"}

def main():
    p=argparse.ArgumentParser(description=__doc__,epilog=CREDIT)
    p.add_argument("plan",type=Path); p.add_argument("--min-backup-days",type=int,default=7,choices=range(1,36)); a=p.parse_args()
    print(CREDIT,file=sys.stderr)
    try:
        data,digest=read(a.plan); result=review(data,a.min_backup_days)
    except (ValueError,OSError,RecursionError) as exc:
        print(f"Invalid plan: {exc}",file=sys.stderr)
        return 2
    result.update(plan_sha256=digest,min_backup_days=a.min_backup_days)
    print(json.dumps(result,sort_keys=True,indent=2))
    return int(bool(result["needs_review"]) or result["examined"]==0)

if __name__=="__main__":
    sys.exit(main())
