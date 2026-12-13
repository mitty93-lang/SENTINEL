# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Review exported procurement requests, purchase lots and approval ceilings."""
import argparse
from collections import defaultdict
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
MAX_MINOR = 10**12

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
        raise ValueError("Invalid identifier or currency code")
    return value

def amount(value):
    if type(value) is not int or not 0<value<=MAX_MINOR:
        raise ValueError("Amount must be a positive integer in minor units")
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

def audit(data):
    fields(data,"schema policy requests lots approvals")
    if type(data["schema"]) is not int or data["schema"]!=1:
        raise ValueError("Expected schema 1")
    policy=data["policy"]
    fields(policy,"currency escalation_minor")
    currency=word(policy["currency"],r"[A-Z]{3}")
    threshold=amount(policy["escalation_minor"])
    requests={}
    for r in records(data["requests"]):
        fields(r,"id requester")
        ident=word(r["id"])
        word(r["requester"])
        if ident in requests:
            raise ValueError("Duplicate request")
        requests[ident]=r
    if not requests:
        raise ValueError("At least one request required")
    lots=defaultdict(list)
    lot_ids=set()
    for lot in records(data["lots"]):
        fields(lot,"id request currency minor committed_at")
        ident=word(lot["id"])
        if ident in lot_ids:
            raise ValueError("Duplicate lot")
        lot_ids.add(ident)
        group=word(lot["request"])
        if group not in requests:
            raise ValueError("Lot refers to unknown request")
        if lot["currency"]!=currency:
            raise ValueError("Mixed or invalid currency")
        amount(lot["minor"])
        time(lot["committed_at"])
        lots[group].append(lot)
    approvals=defaultdict(list)
    seen=set()
    for approval in records(data["approvals"]):
        fields(approval,"id request approver role currency ceiling_minor approved_at")
        ident=word(approval["id"])
        if ident in seen:
            raise ValueError("Duplicate approval event")
        seen.add(ident)
        group=word(approval["request"])
        if group not in requests:
            raise ValueError("Approval refers to unknown request")
        word(approval["approver"])
        if approval["role"] not in ("budget","oversight"):
            raise ValueError("Unknown approval role")
        if approval["currency"]!=currency:
            raise ValueError("Mixed or invalid currency")
        amount(approval["ceiling_minor"])
        time(approval["approved_at"])
        approvals[group].append(approval)
    out=[]
    for group, request in sorted(requests.items()):
        entries=lots[group]
        total=sum(lot["minor"] for lot in entries)
        oldest=min((lot["committed_at"] for lot in entries),default=None)
        budget, oversight={},{}
        excluded=[]
        for a in sorted(approvals[group],key=lambda a:a["id"]):
            reason=None
            if a["approver"]==request["requester"]:
                reason="self_approval"
            elif oldest is None or a["approved_at"]>=oldest:
                reason="not_before_first_commitment"
            elif a["ceiling_minor"]<total:
                reason="below_combined_amount"
            if reason:
                excluded.append({"id":a["id"],"reason":reason})
                continue
            target=budget if a["role"]=="budget" else oversight
            target.setdefault(a["approver"],a["id"])
        evidence=[]
        findings=[]
        escalated=total>=threshold
        if oldest is None:
            findings.append("no_commitment_evidence")
        elif not budget:
            findings.append("missing_budget_approval")
        else:
            first=next(iter(budget))
            if not escalated:
                evidence=[budget[first]]
            elif not oversight:
                findings.append("missing_oversight_approval")
            else:
                second=next(iter(oversight))
                if first==second:
                    second=next((p for p in oversight if p!=first),None)
                    if second is None:
                        second=first
                        first=next((p for p in budget if p!=second),None)
                if first is None:
                    findings.append("roles_not_independent")
                else:
                    evidence=[budget[first],oversight[second]]
        out.append({"request":group,"lot_count":len(entries),"combined_minor":total,
                    "first_commitment":oldest,"escalation_required":escalated,
                    "selected_approvals":evidence,"excluded_approvals":excluded,"findings":findings})
    return {"schema":1,"policy":policy,"requests":out,
            "status":"review" if any(x["findings"] for x in out) else "pass"}

def main():
    print(CREDIT,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("packet",type=Path)
    args=p.parse_args()
    try:
        packet,digest=read(args.packet)
        result=audit(packet)
    except (OSError,ValueError,RecursionError) as e:
        print("LotTally rejected input: "+(str(e) if type(e) is ValueError else type(e).__name__),file=sys.stderr)
        return 2
    result["input_sha256"]=digest
    print(json.dumps(result,indent=2,sort_keys=True))
    return int(result["status"]!="pass")

if __name__=="__main__":
    sys.exit(main())
