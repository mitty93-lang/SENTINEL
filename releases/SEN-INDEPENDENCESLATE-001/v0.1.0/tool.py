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
    fields(data,"schema as_of lookback_days engagements interests attestations")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    as_of=day(data["as_of"])
    lookback=data["lookback_days"]
    if type(lookback) is not int or not 0<=lookback<=1825: raise ValueError("Invalid lookback")
    engagements={}
    for e in collection(data["engagements"]):
        fields(e,"engagement subject assessor contract_owner reviewed_on scope_version")
        k=word(e["engagement"])
        reviewed=day(e["reviewed_on"])
        if k in engagements or reviewed>as_of: raise ValueError("Invalid engagement date or ID")
        engagements[k]=(word(e["subject"]),word(e["assessor"]),word(e["contract_owner"]),reviewed,word(e["scope_version"]))
    records=data["interests"]
    if not isinstance(records,list) or len(records)>20000: raise ValueError("Invalid interest list")
    impacts=defaultdict(list)
    seen=set()
    for x in records:
        fields(x,"interest assessor subject from_date through_date kind")
        k=word(x["interest"])
        if k in seen or x["kind"] not in ("implementation","employment","financial"): raise ValueError("Invalid or duplicate interest")
        seen.add(k)
        first,last=day(x["from_date"]),day(x["through_date"])
        if last<first: raise ValueError("Reversed interest interval")
        impacts[(word(x["assessor"]),word(x["subject"]))].append((k,first,last,x["kind"]))
    attestations={}
    for a in collection(data["attestations"]):
        fields(a,"engagement scope_version attested_on reviewer decision")
        k=word(a["engagement"]); t=day(a["attested_on"])
        if k not in engagements or k in attestations or t>as_of or a["decision"] not in ("approve","hold"): raise ValueError("Invalid attestation")
        attestations[k]=(word(a["scope_version"]),t,word(a["reviewer"]),a["decision"])
    result={}
    for k,(subject,assessor,owner,reviewed,version) in engagements.items():
        relevant=[{"interest":rid,"kind":kind} for rid,first,last,kind in impacts[(assessor,subject)] if first<=reviewed and (reviewed-last).days<=lookback]
        issues=[]
        if relevant: issues.append("interest_in_review_window")
        if assessor==owner: issues.append("assessor_owns_contract")
        a=attestations.get(k)
        if a is None: issues.append("attestation_missing")
        else:
            if a[0]!=version: issues.append("different_scope_version")
            if a[1]<reviewed: issues.append("attestation_predates_review")
            if a[2] in (assessor,owner): issues.append("attestor_not_independent")
            if a[3]=="hold": issues.append("attestation_held")
        result[k]={"state":"review" if issues else "ready","issues":issues,"matching_declared_interests":sorted(relevant,key=lambda r:r["interest"])}
    return result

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
