# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Analyze saved aggregate expenditure cells without imputing missing data."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat
import sys
from collections import Counter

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

def identifiers(values,limit,regex):
    if not isinstance(values,list) or not 1<=len(values)<=limit:
        raise ValueError("Invalid declared dimensions")
    result={word(v,regex) for v in values}
    if len(result)!=len(values):
        raise ValueError("Duplicate declared dimension")
    return result
def report(p):
    fields(p,"schema periods categories currencies cells")
    if type(p["schema"]) is not int or p["schema"]!=1:
        raise ValueError("Expected schema 1")
    period_format=r"[0-9]{4}-Q[1-4]"
    periods=sorted(identifiers(p["periods"],12,period_format))
    categories=sorted(identifiers(p["categories"],256,r"[a-z0-9][a-z0-9_-]{0,63}"))
    currencies=sorted(identifiers(p["currencies"],16,r"[A-Z]{3}"))
    if len(periods)*len(categories)*len(currencies)>10000:
        raise ValueError("Declared grid exceeds 10000 cells")
    cells={}
    if not isinstance(p["cells"],list) or len(p["cells"])>10000:
        raise ValueError("Expected up to 10000 rows")
    allowed=set(periods),set(categories),set(currencies)
    for r in p["cells"]:
        fields(r,"period category currency status minor")
        keys=word(r["period"],period_format),word(r["category"]),word(r["currency"],r"[A-Z]{3}")
        if any(k not in axis for k,axis in zip(keys,allowed)) or keys in cells:
            raise ValueError("Row outside declared dimensions or repeated cell")
        state=r["status"]
        n=r["minor"]
        if state=="reported":
            if type(n) is not int or not 0<=n<=10**12:
                raise ValueError("Reported amounts must be integer minor units")
        elif state!="suppressed" or n is not None:
            raise ValueError("Suppressed amounts must be null and status must be known")
        cells[keys]=(state,n)
    output,comparisons=[],[]
    for c in currencies:
        prior={}
        for q in periods:
            cnt=Counter()
            observed=[]
            for k in categories:
                state,n=cells.get((q,k,c),("missing",None))
                cnt[state]+=1
                if state=="reported":
                    observed.append(n)
                if k in prior:
                    previous,value=prior[k]
                    comparisons.append({"currency":c,"category":k,"from":previous,"to":q,
                        "change_minor":n-value if n is not None and value is not None else None})
                prior[k]=(q,n)
            output.append({"currency":c,"period":q,"reported_cells":cnt["reported"],
                         "missing_cells":cnt["missing"],"suppressed_cells":cnt["suppressed"],
                         "complete_total_minor":sum(observed) if cnt["reported"]==len(categories) else None})
    return {"schema":1,"period_totals":output,"category_changes":comparisons}
def main():
    print(CREDIT,file=sys.stderr)
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("packet",type=Path)
    args=parser.parse_args()
    try:
        data,digest=read(args.packet)
        r=report(data)
    except (OSError,ValueError,RecursionError) as e:
        print("SpendFrame rejected input: "+(str(e) if type(e) is ValueError else type(e).__name__),file=sys.stderr)
        return 2
    r["input_sha256"]=digest
    print(json.dumps(r,indent=2,sort_keys=True))
    return 0
if __name__=="__main__":
    sys.exit(main())
