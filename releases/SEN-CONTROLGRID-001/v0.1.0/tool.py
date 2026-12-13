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

def audit(packet):
    fields(packet,"schema as_of required evidence exemptions")
    if type(packet["schema"]) is not int or packet["schema"]!=1:
        raise ValueError("Expected schema 1")
    cutoff=day(packet["as_of"])
    for key in ("required","evidence","exemptions"):
        if not isinstance(packet[key],list) or len(packet[key])>20000:
            raise ValueError("Expected at most 20000 rows per list")
    obligations={}
    for row in packet["required"]:
        fields(row,"system_class control max_age_days")
        key=word(row["system_class"]),word(row["control"])
        age=row["max_age_days"]
        if key in obligations or type(age) is not int or not 0<=age<=3660:
            raise ValueError("Duplicate obligation or invalid evidence age")
        obligations[key]=age
    if not obligations:
        raise ValueError("Expected at least one required pair")
    observed=defaultdict(list)
    seen=set()
    for row in packet["evidence"]:
        fields(row,"system_class control id observed result")
        key=word(row["system_class"]),word(row["control"])
        uid=word(row["id"])
        if key not in obligations or uid in seen or row["result"] not in ("tested-pass","tested-fail","unconfirmed"):
            raise ValueError("Invalid evidence pair, result or duplicate evidence ID")
        seen.add(uid)
        observed[key].append((day(row["observed"]),uid,row["result"]))
    exemptions={}
    for row in packet["exemptions"]:
        fields(row,"system_class control id starts ends")
        key=word(row["system_class"]),word(row["control"])
        uid=word(row["id"])
        a,b=day(row["starts"]),day(row["ends"])
        if key not in obligations or key in exemptions or uid in seen or a>b:
            raise ValueError("Invalid exemption scope, date interval or duplicate ID")
        seen.add(uid)
        exemptions[key]=(a,b,uid)
    rows=[]
    aggregate=Counter()
    for key,age in sorted(obligations.items()):
        seen_to_date=[r for r in observed[key] if r[0]<=cutoff]
        most_recent=max((r[0] for r in seen_to_date),default=None)
        latest=sorted(r for r in seen_to_date if r[0]==most_recent)
        outcomes={r[2] for r in latest}
        if not latest:
            status="missing"
        elif (cutoff-most_recent).days>age:
            status="stale"
        elif len(outcomes)>1:
            status="conflicting"
        else:
            status={"tested-pass":"covered","tested-fail":"failed","unconfirmed":"unconfirmed"}[next(iter(outcomes))]
        exemption=exemptions.get(key)
        active=bool(exemption and exemption[0]<=cutoff<=exemption[1])
        disposition="exempt" if status!="covered" and active else status
        aggregate[disposition]+=1
        rows.append({"system_class":key[0],"control":key[1],"evidence_status":status,"disposition":disposition,
                     "latest_evidence":[r[1] for r in latest],"future_evidence_count":len(observed[key])-len(seen_to_date),
                     "exemption":exemption[2] if active else None})
    return {"schema":1,"as_of":packet["as_of"],"counts":dict(sorted(aggregate.items())),
            "coverage":{"covered":aggregate["covered"],"required":len(obligations)},"controls":rows}

def main():
    print(CREDIT,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("packet",type=Path)
    args=p.parse_args()
    try:
        data,digest=read(args.packet)
        report=audit(data)
    except (OSError,ValueError,RecursionError) as e:
        print("ControlGrid input rejected: "+(str(e) if type(e) is ValueError else type(e).__name__),file=sys.stderr)
        return 2
    report["input_sha256"]=digest
    print(json.dumps(report,indent=2,sort_keys=True))
    return int(any(row["disposition"] not in ("covered","exempt") for row in report["controls"]))
if __name__=="__main__":
    sys.exit(main())
