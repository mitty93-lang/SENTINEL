# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Prepare a flat transparency table from reviewed aggregate counts."""
import argparse
import csv
import io
import json
import os
from pathlib import Path
import re
import stat
import sys

CREDIT = "Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/NULLIFY"
LIMIT = 2 * 1024 * 1024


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
        raise ValueError("Input exceeds 2 MiB")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=pairs)

def fields(value, keys):
    if not isinstance(value,dict) or set(value)!=set(keys.split()):
        raise ValueError("Unexpected record fields")

def word(value, pattern=r"[a-z0-9][a-z0-9_-]{0,63}"):
    if not isinstance(value,str) or not re.fullmatch(pattern,value):
        raise ValueError("Invalid identifier")
    return value

def dataset(data, expected):
    fields(data,"schema period counts")
    if type(data["schema"]) is not int or data["schema"] != 1:
        raise ValueError("Expected schema 1")
    period=word(data["period"],r"[0-9]{4}-(?:Q[1-4]|0[1-9]|1[0-2])")
    counts=data["counts"]
    if not isinstance(counts,dict) or counts.keys()!=expected:
        raise ValueError("Count IDs must match the template exactly")
    if any(type(n) is not int or not 0<=n<=10**12 for n in counts.values()):
        raise ValueError("Counts must be non-negative integers no greater than 10^12")
    return period,counts

def prepare(template, current, prior=None):
    fields(template,"schema report minimum cells")
    if type(template["schema"]) is not int or template["schema"] != 1:
        raise ValueError("Expected schema 1")
    report=word(template["report"])
    minimum=template["minimum"]
    if type(minimum) is not int or not 3<=minimum<=500:
        raise ValueError("Suppression floor must be 3 to 500")
    ids=template["cells"]
    if not isinstance(ids,list) or not 2<=len(ids)<=10000:
        raise ValueError("Expected 2 to 10000 template cells")
    known={word(x) for x in ids}
    if len(ids)!=len(known):
        raise ValueError("Duplicate template cell")
    if any(x in {"all","sum","total","subtotal","overall","count","grand-total"} for x in ids):
        raise ValueError("Aggregate total cells are not supported")
    period,counts=dataset(current,known)
    previous=None
    if prior is not None:
        previous,old=dataset(prior,known)
        if (previous[5]=="Q")!=(period[5]=="Q") or previous>=period:
            raise ValueError("Prior period must be earlier and of the same granularity")
    rows=[]
    for key in ids:
        n=counts[key]
        changed_small=prior is not None and 0<abs(n-old[key])<minimum
        rows.append({"cell":key,"count":None if n<minimum or changed_small else n})
    return {"schema":1,"report":report,"period":period,"minimum":minimum,"cells":rows}

def encode(report, fmt):
    if fmt=="json":
        return json.dumps(report,indent=2,sort_keys=True)+"\n"
    buffer=io.StringIO(newline="")
    out=csv.writer(buffer,lineterminator="\n")
    out.writerow(["report","period","minimum","cell","count"])
    for row in report["cells"]:
        out.writerow([report["report"],report["period"],report["minimum"],row["cell"],
                     "suppressed" if row["count"] is None else row["count"]])
    return buffer.getvalue()

def main():
    print(CREDIT,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("template",type=Path)
    p.add_argument("counts",type=Path)
    p.add_argument("--prior",type=Path,help="Optional earlier raw count file for same cells")
    p.add_argument("--format",choices=("json","csv"),default="json")
    args=p.parse_args()
    try:
        report=prepare(read(args.template),read(args.counts),read(args.prior) if args.prior else None)
        output=encode(report,args.format)
    except (OSError,ValueError,RecursionError) as e:
        print("CountVeil input rejected: "+(str(e) if type(e) is ValueError else type(e).__name__),file=sys.stderr)
        return 2
    sys.stdout.buffer.write(output.encode("utf-8"))
    return 0
if __name__=="__main__":
    sys.exit(main())
