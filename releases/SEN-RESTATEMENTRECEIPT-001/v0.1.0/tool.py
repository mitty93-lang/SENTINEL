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
    fields(data,"schema releases")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    def count(x):
        if x is not None and (type(x) is not int or not 0<=x<=10**12): raise ValueError("Invalid aggregate")
        return x
    def values(rows, cutoff):
        answer={}
        for x in collection(rows):
            fields(x,"metric period count")
            k=(word(x["metric"]),day(x["period"]))
            if k in answer or k[1]>cutoff: raise ValueError("Invalid period or duplicate aggregate")
            answer[k]=count(x["count"])
        return answer
    out={}
    for r in collection(data["releases"]):
        fields(r,"id publisher prior_date current_date prior current receipts")
        ident=word(r["id"]); publ=word(r["publisher"])
        start,end=day(r["prior_date"]),day(r["current_date"])
        if start>=end or ident in out: raise ValueError("Invalid release pair")
        old=values(r["prior"],start); new=values(r["current"],end)
        received={}
        rr=r["receipts"]
        if not isinstance(rr,list) or len(rr)>20000: raise ValueError("Invalid receipts")
        for p in rr:
            fields(p,"metric period old new reason reviewer approved_date")
            k=(word(p["metric"]),day(p["period"]))
            reason=word(p["reason"])
            if k in received or reason not in ("corrected-count","method-change","coverage-change","suppression-change"):
                raise ValueError("Duplicate or invalid receipt")
            received[k]=(count(p["old"]),count(p["new"]),word(p["reviewer"]),day(p["approved_date"]))
        issues=[]; corrected=0; unknown_transition=0; numeric_delta=0
        for key in sorted(old.keys()|new.keys()|received.keys()):
            metric,period=key; problems=[]; legacy=period<=start
            if key in old and key not in new: problems.append("prior_row_removed")
            elif key in new and key not in old and legacy: problems.append("historical_row_added")
            elif key in old and key in new and old[key]!=new[key]:
                corrected+=1
                if old[key] is None or new[key] is None: unknown_transition+=1
                else: numeric_delta+=new[key]-old[key]
                receipt=received.get(key)
                if receipt is None: problems.append("receipt_missing")
                else:
                    p,q,reviewer,when=receipt
                    if (p,q)!=(old[key],new[key]): problems.append("receipt_counts_mismatch")
                    if reviewer==publ: problems.append("receipt_not_independent")
                    if not start<when<=end: problems.append("approval_outside_publication_interval")
            elif key in received:
                problems.append("receipt_without_change")
            if problems: issues.append({"metric":metric,"period":period.isoformat(),"codes":problems})
        out[ident]={"state":"review" if issues else "ready","issues":issues,"changed_rows":corrected,
                    "null_transition_rows":unknown_transition,"sum_of_known_corrections":numeric_delta}
    return out

def main():
    parser=argparse.ArgumentParser(description="Verify historical public aggregate corrections against independent dated receipts.")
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
