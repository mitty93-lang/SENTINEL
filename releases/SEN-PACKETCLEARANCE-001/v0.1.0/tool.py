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
    fields(data,"schema as_of packets receipts")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    today=day(data["as_of"])
    want=("redaction","accessible-format","publication")
    digest_pattern=r"[0-9a-f]{64}"
    packets={}
    for p in collection(data["packets"]):
        fields(p,"packet revision digest prepared_on embargo_until owner")
        k=word(p["packet"]); t=day(p["prepared_on"]); hold=day(p["embargo_until"])
        if k in packets or t>today or hold<t: raise ValueError("Invalid packet")
        packets[k]=(word(p["revision"]),word(p["digest"],digest_pattern),t,hold,word(p["owner"]))
    reviews=defaultdict(dict)
    for r in collection(data["receipts"]):
        fields(r,"packet revision digest role decided_on reviewer disposition")
        k,role=word(r["packet"]),word(r["role"]); date=day(r["decided_on"])
        if k not in packets or role not in want or role in reviews[k] or date>today or r["disposition"] not in ("pass","hold"): raise ValueError("Invalid packet review")
        reviews[k][role]=(word(r["revision"]),word(r["digest"],digest_pattern),date,word(r["reviewer"]),r["disposition"])
    result={}
    for k,(rev,digest,prepared,hold,owner) in sorted(packets.items()):
        by_role=reviews[k]
        faults=[]
        identities=set()
        if today<hold: faults.append("embargo_active")
        for role in want:
            r=by_role.get(role)
            if not r:
                faults.append(role+"_missing")
                continue
            if r[:2]!=(rev,digest): faults.append(role+"_other_packet")
            if r[2]<prepared: faults.append(role+"_before_preparation")
            if r[3]==owner or r[3] in identities: faults.append(role+"_not_independent")
            if r[4]=="hold": faults.append(role+"_held")
            identities.add(r[3])
        pub=by_role.get("publication")
        if pub and any(pub[2]<by_role[x][2] for x in want[:-1] if x in by_role): faults.append("publication_before_prerequisites")
        result[k]={"state":"review" if faults else "ready","revision":rev,"issues":faults,"embargo_until":hold.isoformat()}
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
