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
    from datetime import datetime
    fields(data,"schema as_of requests")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    def stamp(x):
        return datetime.strptime(word(x,r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}Z"),"%Y-%m-%dT%H:%MZ")
    now=stamp(data["as_of"]); out={}
    for r in collection(data["requests"]):
        fields(r,"id requester requested eligible_from approval activation_receipt")
        ident=word(r["id"]); req=word(r["requester"]); requested=stamp(r["requested"]); eligible=stamp(r["eligible_from"])
        if ident in out or requested>now or eligible<requested: raise ValueError("Invalid request chronology")
        approval=r["approval"]; activation=r["activation_receipt"]; issues=[]; signed=None
        if approval is None:
            if eligible<=now: issues.append("approval_missing")
        else:
            fields(approval,"reviewer at")
            reviewer=word(approval["reviewer"]); signed=stamp(approval["at"])
            if signed>now: raise ValueError("Future approval receipt")
            if signed<requested: issues.append("approval_precedes_request")
            if reviewer==req: issues.append("approval_not_independent")
        if activation is not None:
            active=stamp(activation)
            if active>now: raise ValueError("Future activation receipt")
            if signed is None: issues.append("activation_without_approval")
            elif signed>active: issues.append("activation_before_approval")
            if active<eligible: issues.append("activation_before_eligibility")
        elif eligible<=now and signed is not None:
            issues.append("activation_receipt_missing")
        out[ident]={"state":"review" if issues else "ready","issues":issues,"pending_for_eligibility":eligible>now}
    return out

def main():
    parser=argparse.ArgumentParser(description="JoinerApprovalWindow: offline evidence review.")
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
