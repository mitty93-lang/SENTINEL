# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""SurveyCost: local cost modeling for defensive assessment work."""
import argparse
from decimal import Decimal, ROUND_HALF_UP
import hashlib
import json
from pathlib import Path
import re
import sys

CREDIT="Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/NULLIFY"
CASES=("low","base","high")
CAP=1024*1024
ID=re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,79}",re.ASCII)
DEC=re.compile(r"(?:0|[1-9][0-9]{0,9})(?:\.[0-9]{1,2})?",re.ASCII)
CENT=Decimal("0.01")


def unique(pairs):
    out={}
    for k,v in pairs:
        if k in out:
            raise ValueError("Duplicate JSON key.")
        out[k]=v
    return out


def obj(x,fields):
    if type(x) is not dict or set(x)!=set(fields.split()):
        raise ValueError("Expected exactly these fields: "+fields)
    return x


def opaque(x):
    if not isinstance(x,str) or not ID.fullmatch(x):
        raise ValueError("Provide a short opaque identifier.")
    return x


def amount(x):
    if not isinstance(x,str) or not DEC.fullmatch(x):
        raise ValueError("Use decimal strings, at most 10 integer and two fractional digits.")
    return Decimal(x)


def amounts(x):
    obj(x,"low base high")
    d={k:amount(x[k]) for k in CASES}
    if not d["low"]<=d["base"]<=d["high"]:
        raise ValueError("Each estimate must satisfy low <= base <= high.")
    return d


def arr(x,maximum):
    if type(x) is not list or len(x)>maximum:
        raise ValueError("Invalid list length.")
    return x


def cents_money(d):
    return d.quantize(CENT,rounding=ROUND_HALF_UP)


def text(d):
    return str(cents_money(d))


def model(raw):
    if len(raw)>CAP:
        raise ValueError("Input exceeds 1 MiB.")
    p=obj(json.loads(raw.decode("utf-8"),object_pairs_hook=unique),"currency contingency_percent budget rates activities fixed")
    market=p["currency"]
    if not isinstance(market,str) or not re.fullmatch(r"[A-Z]{3}",market,re.ASCII):
        raise ValueError("Supply one uppercase three-letter currency per input.")
    pct=amount(p["contingency_percent"])
    if pct>100:
        raise ValueError("Contingency must not exceed 100 percent.")
    budget=amount(p["budget"]) if p["budget"] is not None else None
    rates={}
    for r in arr(p["rates"],200):
        obj(r,"id hourly_rate")
        k=opaque(r["id"])
        if k in rates:
            raise ValueError("Duplicate rate identifier.")
        rates[k]=amount(r["hourly_rate"])
    labor=[]
    fixed=[]
    seen=set()
    for a in arr(p["activities"],2000):
        obj(a,"id rate hours")
        k=opaque(a["id"])
        rate=opaque(a["rate"])
        if k in seen or rate not in rates:
            raise ValueError("Duplicate line identifier or unknown rate.")
        seen.add(k)
        hrs=amounts(a["hours"])
        labor.append((k,{case:cents_money(hrs[case]*rates[rate]) for case in CASES}))
    for f in arr(p["fixed"],2000):
        obj(f,"id amounts")
        k=opaque(f["id"])
        if k in seen:
            raise ValueError("Duplicate line identifier.")
        seen.add(k)
        fixed.append((k,amounts(f["amounts"])))
    if not seen:
        raise ValueError("At least one activity or fixed cost is required.")
    def lines(rows):
        return [{"id":k,"costs":{c:text(d[c]) for c in CASES}} for k,d in sorted(rows)]
    scenarios={}
    for c in CASES:
        l=sum((d[c] for _,d in labor), Decimal(0))
        f=sum((d[c] for _,d in fixed), Decimal(0))
        contingency=cents_money((l+f)*pct/100)
        total=l+f+contingency
        scenarios[c]={"labor":text(l),"fixed":text(f),"subtotal":text(l+f),
                      "contingency":text(contingency),"total":text(total),
                      "budget_delta":text(budget-total) if budget is not None else None}
    return {"currency":market,"budget":text(budget) if budget is not None else None,
            "scenarios":scenarios,"labor_lines":lines(labor),"fixed_lines":lines(fixed),
            "sha256":hashlib.sha256(raw).hexdigest(),"attribution":CREDIT}


def main(argv=None):
    print(CREDIT,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path)
    p.add_argument("--fail-base-over-budget",action="store_true")
    a=p.parse_args(argv)
    try:
        with a.plan.open("rb") as f:
            r=model(f.read(CAP+1))
        if a.fail_base_over_budget and r["budget"] is None:
            raise ValueError("Set a plan budget before enabling the budget check.")
    except (ValueError, OSError, RecursionError) as e:
        p.exit(2,"surveycost: "+str(e)+"\n")
    print(json.dumps(r,indent=2,sort_keys=True))
    return int(a.fail_base_over_budget and Decimal(r["scenarios"]["base"]["budget_delta"])<0)


if __name__ == "__main__":
    sys.exit(main())
