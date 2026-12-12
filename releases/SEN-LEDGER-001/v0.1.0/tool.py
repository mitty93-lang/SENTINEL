# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Organize cited public annual metrics and compare adjacent years within a series."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit

CREDIT = "Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/NULLIFY"
KEY=re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}")


def unique(fields):
    result={}
    for k,v in fields:
        if k in result:
            raise ValueError("duplicate JSON key")
        result[k]=v
    return result


def ledger(records):
    if not isinstance(records,list) or not 1<=len(records)<=10000:
        raise ValueError("expected 1–10,000 rows")
    groups=defaultdict(dict)
    fields={"publisher","series","scope","unit","year","value","source"}
    for n,row in enumerate(records,1):
        if not isinstance(row,dict) or set(row)!=fields:
            raise ValueError(f"invalid row shape: {n}")
        key=tuple(row[c] for c in ("publisher","series","scope","unit"))
        if any(not isinstance(v,str) or not KEY.fullmatch(v) for v in key):
            raise ValueError(f"invalid series key: {n}")
        year,val,url=(row[k] for k in ("year","value","source"))
        if type(year) is not int or not 1900<=year<=2200 or type(val) is not int or not 0<=val<=10**18:
            raise ValueError(f"invalid year or count: {n}")
        if not isinstance(url,str) or len(url)>2048 or any(ord(c)<33 for c in url):
            raise ValueError(f"invalid citation URL: {n}")
        parsed=urlsplit(url)
        if parsed.scheme!="https" or not parsed.hostname or parsed.username is not None:
            raise ValueError(f"citation requires HTTPS without user information: {n}")
        if year in groups[key]:
            raise ValueError(f"duplicate series year: {n}")
        groups[key][year]={"year":year,"value":val,"source":url}
    series=[]
    for (publisher,metric,scope,unit),values in sorted(groups.items()):
        items=[]
        for year,rec in sorted(values.items()):
            prior=values.get(year-1)
            items.append(dict(rec,change_from_previous_year=rec["value"]-prior["value"] if prior else None))
        series.append(dict(publisher=publisher,series=metric,scope=scope,unit=unit,records=items))
    return {"schema":"sentinel.disclosure-ledger.v1","series":series}


def main():
    print(CREDIT,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("disclosures",type=Path)
    a=p.parse_args()
    try:
        if not a.disclosures.is_file():
            raise ValueError("input must be a regular file")
        limit=16*1024*1024
        with a.disclosures.open("rb") as f:
            raw=f.read(limit+1)
        if len(raw)>limit:
            raise ValueError("input exceeds 16 MiB")
        print(json.dumps(ledger(json.loads(raw.decode("utf-8-sig"),object_pairs_hook=unique)),indent=2,sort_keys=True))
    except (ValueError,OSError,RecursionError) as exc:
        print(f"ledger rejected: {exc}",file=sys.stderr)
        return 2
    return 0

if __name__=="__main__":
    sys.exit(main())
