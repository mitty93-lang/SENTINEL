# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Compare approved mobile data-use evidence with a normalized store-label snapshot."""
import argparse
from collections import defaultdict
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

def rows(value):
    if not isinstance(value,list) or len(value)>20000:
        raise ValueError("Expected up to 20000 records per list")
    return value

def string_tuple(row):
    kind=word(row["data_type"])
    purpose=word(row["purpose"])
    if row["action"] not in ("collect","share"):
        raise ValueError("Unknown data action")
    return kind,row["action"],purpose

def audit(packet):
    fields(packet,"schema inventory label")
    if type(packet["schema"]) is not int or packet["schema"]!=1:
        raise ValueError("Expected schema 1")
    inv,label=packet["inventory"],packet["label"]
    fields(inv,"release complete entries")
    fields(label,"release entries")
    if type(inv["complete"]) is not bool:
        raise ValueError("Inventory completion must be boolean")
    word(inv["release"])
    word(label["release"])
    if inv["release"]!=label["release"]:
        raise ValueError("Inventory and label must target the same release")
    declarations=set()
    for row in rows(label["entries"]):
        fields(row,"data_type action purpose")
        t=string_tuple(row)
        if t in declarations:
            raise ValueError("Duplicate label row")
        declarations.add(t)
    seen=set()
    includes=defaultdict(list)
    deferred=defaultdict(list)
    exemptions=defaultdict(list)
    for row in rows(inv["entries"]):
        fields(row,"data_type action purpose flow_source disposition receipt")
        t=string_tuple(row)
        source,receipt=word(row["flow_source"]),word(row["receipt"])
        key=source,t
        if key in seen:
            raise ValueError("Repeated inventory flow and data-use entry")
        seen.add(key)
        mode=row["disposition"]
        if mode=="disclose":
            includes[t].append(receipt)
        elif mode=="review":
            deferred[t].append(receipt)
        elif mode=="except":
            exemptions[t].append(receipt)
        else:
            raise ValueError("Unknown inventory disposition")
    results=[]
    for t in sorted(declarations | includes.keys() | deferred.keys() | exemptions.keys()):
        kind,action,purpose=t
        stated=t in declarations
        issues=[]
        if t in deferred:
            issues.append("unresolved_owner_review")
        if t in includes and not stated:
            issues.append("missing_label_entry")
        if stated and t not in includes:
            issues.append("no_disclose_inventory_basis")
        results.append({"data_type":kind,"action":action,"purpose":purpose,
                        "in_label":stated,"disclose_receipts":sorted(set(includes[t])),
                        "review_receipts":sorted(set(deferred[t])),
                        "exception_receipts":sorted(set(exemptions[t])),"findings":issues})
    blockers=[] if inv["complete"] else ["inventory_incomplete"]
    return {"schema":1,"release":inv["release"],"status":"review" if blockers or any(r["findings"] for r in results) else "match",
            "blockers":blockers,"rows":results}

def main():
    print(CREDIT,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("packet",type=Path)
    args=p.parse_args()
    try:
        data,digest=read(args.packet)
        report=audit(data)
    except (OSError,ValueError,RecursionError) as e:
        print("AppLabelCheck input rejected: "+(str(e) if type(e) is ValueError else type(e).__name__),file=sys.stderr)
        return 2
    report["input_sha256"]=digest
    print(json.dumps(report,indent=2,sort_keys=True))
    return int(report["status"]!="match")
if __name__=="__main__":
    sys.exit(main())
