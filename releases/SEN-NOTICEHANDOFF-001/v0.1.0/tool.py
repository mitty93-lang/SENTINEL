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
    fields(data,"schema as_of cases decisions")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError()
    at=day(data["as_of"]); cases={}; selected=defaultdict(list); seen=set(); ignored=Counter()
    for x in collection(data["cases"]):
        fields(x,"id draft deadline parties"); k=word(x["id"]); parties=x["parties"]
        if k in cases or not isinstance(parties,list) or not 1<=len(parties)<=128 or len({word(v) for v in parties})!=len(parties): raise ValueError()
        cases[k]=word(x["draft"]),day(x["deadline"]),set(parties)
    if not isinstance(data["decisions"],list) or len(data["decisions"])>20000: raise ValueError()
    for x in data["decisions"]:
        fields(x,"id case draft party date decision"); i=word(x["id"]); k=word(x["case"]); party=word(x["party"]); draft=word(x["draft"]); dt=day(x["date"])
        if i in seen or k not in cases or party not in cases[k][2] or x["decision"] not in ("agree","hold","abstain"): raise ValueError()
        seen.add(i)
        if draft!=cases[k][0] or dt>at: ignored[k]+=1
        else: selected[k,party].append((dt,i,x["decision"]))
    out={}
    for k,(draft,deadline,parties) in sorted(cases.items()):
        summary={}
        for p in sorted(parties):
            pool=selected[k,p]; dt=max((r[0] for r in pool),default=None)
            newest=[r for r in pool if r[0]==dt]; values={r[2] for r in newest}
            status="missing" if not newest else "conflicting" if len(values)>1 else newest[0][2]
            summary[p]=dict(status=status,receipts=sorted(r[1] for r in newest))
        missing=[p for p,v in summary.items() if v["status"]!="agree"]
        out[k]=dict(state="review" if missing else "ready",draft=draft,days_until_deadline=(deadline-at).days,
                    unresolved_parties=missing,party_decisions=summary,ignored_decisions=ignored[k])
    return out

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
