# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Review local due-diligence milestone evidence without publishing private records."""
import argparse
from collections import defaultdict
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

STEPS=("assessment","consultation","mitigation","verification")
def rows(value):
    if not isinstance(value,list) or len(value)>16000:
        raise ValueError("Expected up to 16000 records per list")
    return value

def audit(packet):
    fields(packet,"schema as_of cases evidence")
    if type(packet["schema"]) is not int or packet["schema"]!=1:
        raise ValueError("Expected schema 1")
    cutoff=day(packet["as_of"])
    cases={}
    for row in rows(packet["cases"]):
        fields(row,"id owner opened due remedy_required")
        key=word(row["id"])
        opened,due=day(row["opened"]),day(row["due"])
        if key in cases or due<opened or type(row["remedy_required"]) is not bool:
            raise ValueError("Repeated case, invalid due period or invalid remedy policy")
        cases[key]=(word(row["owner"]),opened,due,row["remedy_required"])
    if not 1<=len(cases)<=2000:
        raise ValueError("Expected 1 to 2000 cases")
    evidence=defaultdict(list)
    seen=set()
    for row in rows(packet["evidence"]):
        fields(row,"id case kind actor date outcome")
        key=word(row["case"])
        uid=word(row["id"])
        if key not in cases or uid in seen or row["kind"] not in (*STEPS,"remedy"):
            raise ValueError("Invalid evidence reference, kind, or duplicate ID")
        seen.add(uid)
        if row["outcome"] not in ("recorded","unresolved"):
            raise ValueError("Unknown evidence outcome")
        evidence[key].append((day(row["date"]),uid,row["kind"],word(row["actor"]),row["outcome"]))
    result=[]
    for key,(owner,opened,due,remedy) in sorted(cases.items()):
        by_kind=defaultdict(list)
        rejected=[]
        for when,uid,kind,actor,value in sorted(evidence[key]):
            why=None
            if when<opened or when>cutoff:
                why="outside_record_window"
            elif kind=="verification" and actor==owner:
                why="verification_not_independent_of_owner"
            if why:
                rejected.append({"evidence":uid,"reason":why})
            else:
                by_kind[kind].append((when,uid,actor,value))
        chain={}
        blocked=None
        earlier=opened
        mitigators=set()
        for kind in (*STEPS,"remedy") if remedy else STEPS:
            available=by_kind[kind]
            if kind=="verification":
                violating=[r for r in available if r[2] in mitigators]
                rejected.extend({"evidence":r[1],"reason":"verification_not_independent_of_mitigator"} for r in violating)
                available=[r for r in available if r[2] not in mitigators]
            if not available:
                blocked={"step":kind,"reason":"missing_eligible_evidence"}
                break
            latest=available[-1][0]
            selected=[r for r in available if r[0]==latest]
            if latest<earlier:
                blocked={"step":kind,"reason":"out_of_order"}
                break
            if any(r[3]!="recorded" for r in selected):
                blocked={"step":kind,"reason":"unresolved_latest_evidence"}
                break
            if kind=="mitigation":
                mitigators={r[2] for r in available}
            earlier=latest
            chain[kind]=[r[1] for r in selected]
        complete=blocked is None
        result.append({"case":key,"status":"record_complete" if complete else "review",
                       "overdue":not complete and due<cutoff,"completed_after_due":complete and earlier>due,
                       "accepted_evidence":chain,"next_gap":blocked,"excluded":sorted(rejected,key=lambda r:r["evidence"])})
    return {"schema":1,"as_of":packet["as_of"],"status":"review" if any(r["next_gap"] for r in result) else "record_complete",
            "cases":result}

def main():
    print(CREDIT,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("packet",type=Path)
    args=p.parse_args()
    try:
        packet,digest=read(args.packet)
        result=audit(packet)
    except (OSError,ValueError,RecursionError) as e:
        print("ImpactLedger rejected input: "+(str(e) if type(e) is ValueError else type(e).__name__),file=sys.stderr)
        return 2
    result["input_sha256"]=digest
    print(json.dumps(result,indent=2,sort_keys=True))
    return int(result["status"]=="review")
if __name__=="__main__":
    sys.exit(main())
