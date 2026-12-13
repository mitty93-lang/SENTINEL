# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Reconstruct an administrative assessment queue from saved handoff records."""
import argparse
from collections import defaultdict, Counter
from datetime import datetime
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

def time(value):
    if not isinstance(value,str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z",value):
        raise ValueError("Time must be YYYY-MM-DDTHH:MM:SSZ")
    try:
        datetime.strptime(value,"%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        raise ValueError("Invalid UTC calendar time") from None
    return value

def records(value):
    if not isinstance(value,list) or len(value)>50000:
        raise ValueError("Expected up to 50000 records per array")
    return value

ACTIONS={"open","assign","submit","return","accept","reopen"}
def audit(p):
    fields(p,"schema as_of cases events")
    if type(p["schema"]) is not int or p["schema"]!=1:
        raise ValueError("Expected schema 1")
    cutoff=time(p["as_of"])
    cases={}
    for case in records(p["cases"]):
        fields(case,"id coordinator reviewers")
        uid,coord=word(case["id"]),word(case["coordinator"])
        reviewers=case["reviewers"]
        if uid in cases or not isinstance(reviewers,list) or not 1<=len(reviewers)<=16:
            raise ValueError("Duplicate case or invalid reviewer list")
        names={word(x) for x in reviewers}
        if len(names)!=len(reviewers):
            raise ValueError("Duplicate reviewer")
        cases[uid]=coord,names
    if not 1<=len(cases)<=2000:
        raise ValueError("Expected 1 to 2000 cases")
    events=defaultdict(dict)
    for e in records(p["events"]):
        fields(e,"case seq at action actor assignee receipt")
        key,actor=word(e["case"]),word(e["actor"])
        seq=e["seq"]
        when=time(e["at"])
        action=e["action"]
        if key not in cases or type(seq) is not int or not 1<=seq<=50000 or seq in events[key]:
            raise ValueError("Unknown case or invalid/repeated sequence")
        if not isinstance(action,str) or action not in ACTIONS:
            raise ValueError("Unknown workflow action")
        if action=="assign":
            word(e["assignee"])
        elif e["assignee"] is not None:
            raise ValueError("Only an assignment has an assignee")
        if action in ("submit","return","accept","reopen"):
            word(e["receipt"])
        elif e["receipt"] is not None:
            raise ValueError("Receipt not expected for this event")
        events[key][seq]=(when,action,actor,e["assignee"],e["receipt"])
    output=[]
    for key,(coord,reviewers) in sorted(cases.items()):
        state,assignee,last_receipt="not_opened",None,None
        problems=[]
        items=events[key]
        last_time=""
        last_seq=0
        future=sum(e[0]>cutoff for e in items.values())
        for seq in sorted(items):
            when,action,actor,target,receipt=items[seq]
            if when<last_time:
                problems.append({"seq":seq,"code":"timestamp_order_conflict"})
                break
            last_time=when
            if when>cutoff:
                continue
            reason=None
            if seq!=last_seq+1:
                reason="missing_sequence"
            elif action in ("open","assign","reopen") and actor!=coord:
                reason="not_coordinator"
            elif action=="submit" and actor!=assignee:
                reason="not_assigned_assessor"
            elif action in ("return","accept") and (actor not in reviewers or actor==assignee):
                reason="not_independent_reviewer"
            else:
                valid={"open":{"not_opened"},"assign":{"open","in_progress"},"submit":{"in_progress"},
                       "return":{"in_review"},"accept":{"in_review"},"reopen":{"closed"}}[action]
                if state not in valid:
                    reason="invalid_transition"
            if reason:
                problems.append({"seq":seq,"code":reason})
                break
            if action=="assign":
                assignee=target
            if action=="reopen":
                assignee=None
            state={"open":"open","assign":"in_progress","submit":"in_review","return":"in_progress",
                   "accept":"closed","reopen":"open"}[action]
            last_seq=seq
            last_receipt=receipt
        output.append({"case":key,"state":state,"last_applied_seq":last_seq,"last_receipt":last_receipt,
                       "future_records":future,"findings":problems})
    return {"schema":1,"as_of":cutoff,"status":"review" if any(r["findings"] for r in output) else "valid",
            "queue_counts":dict(sorted(Counter(r["state"] for r in output).items())),"cases":output}
def main():
    print(CREDIT,file=sys.stderr)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("packet",type=Path)
    args=cli.parse_args()
    try:
        data,digest=read(args.packet)
        result=audit(data)
    except (OSError,ValueError,RecursionError) as e:
        print("CaseHandoff input rejected: "+(str(e) if type(e) is ValueError else type(e).__name__),file=sys.stderr)
        return 2
    result["input_sha256"]=digest
    print(json.dumps(result,indent=2,sort_keys=True))
    return int(result["status"]=="review")
if __name__=="__main__":
    sys.exit(main())
