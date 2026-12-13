# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Review the provenance manifest of benign defensive detection fixtures."""
import argparse
from collections import Counter, defaultdict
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

def audit(packet):
    fields(packet,"schema required_families minimum_holdout fixtures")
    if type(packet["schema"]) is not int or packet["schema"]!=1:
        raise ValueError("Expected schema 1")
    floor=packet["minimum_holdout"]
    if type(floor) is not int or not 1<=floor<=10000:
        raise ValueError("Expected a minimum holdout of 1 to 10000")
    families=packet["required_families"]
    if not isinstance(families,list) or not 1<=len(families)<=256:
        raise ValueError("Expected 1 to 256 expected fixture families")
    families={word(x) for x in families}
    if len(families)!=len(packet["required_families"]):
        raise ValueError("Duplicate expected fixture family")
    fixtures=packet["fixtures"]
    if not isinstance(fixtures,list) or not 1<=len(fixtures)<=50000:
        raise ValueError("Expected 1 to 50000 fixture metadata rows")
    groups=defaultdict(lambda: defaultdict(list))
    digests=defaultdict(lambda: defaultdict(list))
    holdout=defaultdict(set)
    unique={}
    counts=Counter()
    for r in fixtures:
        fields(r,"id group sha256 family split")
        uid=word(r["id"])
        if uid in unique:
            raise ValueError("Duplicate fixture identifier")
        group=word(r["group"])
        unique[uid]=group
        digest=word(r["sha256"],r"[0-9a-f]{64}")
        family=word(r["family"])
        split=r["split"]
        if family not in families or split not in ("tuning","holdout"):
            raise ValueError("Unknown fixture family or split")
        groups[group][split].append(uid)
        digests[digest][split].append(uid)
        counts[split]+=1
        if split=="holdout": holdout[family].add(group)
    issues=[]
    tainted=set()
    for reason,collections in (("same_source_group_across_splits",groups),("same_content_across_splits",digests)):
        for membership in collections.values():
            if len(membership)==2:
                tainted.update(unique[u] for u in membership["holdout"])
                issues.append({"code":reason,"tuning":sorted(membership["tuning"]),"holdout":sorted(membership["holdout"])})
    for membership in digests.values():
        ids=membership.get("holdout",[])
        dedup_groups={unique[u] for u in ids}
        if len(dedup_groups)>1:
            tainted.update(dedup_groups)
            issues.append({"code":"same_content_in_multiple_holdout_groups","tuning":[],"holdout":sorted(ids)})
    issues.sort(key=lambda item:(item["code"],item["tuning"],item["holdout"]))
    for split in ("tuning","holdout"):
        if counts[split]==0:issues.append({"code":"empty_split","split":split})
    coverage=[]
    for family in sorted(families):
        n=len(holdout[family]-tainted)
        coverage.append({"family":family,"distinct_holdout_source_groups":n})
        if n<floor:issues.append({"code":"insufficient_independent_holdout","family":family,"need":floor,"has":n})
    return {"schema":1,"status":"review" if issues else "pass","splits":dict(sorted(counts.items())),
            "findings":issues,"coverage":coverage}

def main():
    print(CREDIT,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("packet",type=Path)
    args=p.parse_args()
    try:
        data,digest=read(args.packet)
        report=audit(data)
    except (OSError,ValueError,RecursionError) as e:
        print("FixtureFence input rejected: "+(str(e) if type(e) is ValueError else type(e).__name__),file=sys.stderr)
        return 2
    report["input_sha256"]=digest
    print(json.dumps(report,indent=2,sort_keys=True))
    return int(report["status"]=="review")
if __name__=="__main__":
    sys.exit(main())
