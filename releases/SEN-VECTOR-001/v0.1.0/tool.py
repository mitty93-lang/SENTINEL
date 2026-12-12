# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Reconcile public advisory identifiers with authorized local remediation records."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit

CREDIT="Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/NULLIFY"
ADVISORY=re.compile(r"(?:CVE-[0-9]{4}-[0-9]{4,16}|DEMO-[0-9]{1,16})")
RECEIPT=re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,95}")
STATUS={"open","mitigated","remediated","not_applicable","accepted_risk"}
CLOSED=STATUS-{"open"}


def unique(fields):
    d={}
    for k,v in fields:
        if k in d:
            raise ValueError("duplicate JSON field")
        d[k]=v
    return d


def load(path):
    if not path.is_file():
        raise ValueError("input must be a regular file")
    maximum=16*1024*1024
    with path.open("rb") as f:
        data=f.read(maximum+1)
    if len(data)>maximum:
        raise ValueError("review file exceeds 16 MiB")
    return json.loads(data.decode("utf-8-sig"),object_pairs_hook=unique)


def index(records,fields):
    if not isinstance(records,list) or len(records)>100000:
        raise ValueError("expected a bounded list")
    out={}
    for i,r in enumerate(records,1):
        if not isinstance(r,dict) or set(r)!=fields:
            raise ValueError(f"invalid row fields at position {i}")
        k=r["id"]
        if not isinstance(k,str) or not ADVISORY.fullmatch(k) or k in out:
            raise ValueError(f"invalid or duplicate advisory ID at position {i}")
        out[k]=r
    return out


def reconcile(advisories,records):
    a=index(advisories,{"id","source"})
    b=index(records,{"id","status","receipt"})
    if not a:
        raise ValueError("advisory list must not be empty")
    for item in a.values():
        s=item["source"]
        if not isinstance(s,str) or len(s)>2048 or any(ord(c)<33 for c in s):
            raise ValueError("invalid advisory source")
        url=urlsplit(s)
        if url.scheme!="https" or not url.hostname or url.username is not None:
            raise ValueError("expected advisory HTTPS citation")
    for item in b.values():
        s,receipt=item["status"],item["receipt"]
        if not isinstance(s,str) or s not in STATUS:
            raise ValueError("invalid disposition")
        if receipt is not None and (not isinstance(receipt,str) or not RECEIPT.fullmatch(receipt)):
            raise ValueError("receipt must be an opaque ID or null")
    rows=[]
    for k,r in sorted(a.items()):
        evidence=b.get(k)
        if evidence is None:
            outcome="missing_record"
        elif evidence["status"] in CLOSED and evidence["receipt"] is None:
            outcome="missing_receipt"
        elif evidence["status"]=="open":
            outcome="open"
        else:
            outcome="receipt_recorded"
        rows.append(dict(id=k,citation=r["source"],outcome=outcome))
    counts=dict(Counter(row["outcome"] for row in rows))
    extras=sorted(b.keys()-a.keys())
    return {"schema":"sentinel.remediation-evidence.v1","counts":counts,"entries":rows,
            "out_of_scope_local_ids":extras,"complete":not extras and counts.get("receipt_recorded",0)==len(rows)}


def main():
    print(CREDIT,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("advisories",type=Path);p.add_argument("records",type=Path)
    a=p.parse_args()
    try:
        report=reconcile(load(a.advisories),load(a.records))
    except (ValueError,OSError,RecursionError) as e:
        print(f"review rejected: {e}",file=sys.stderr)
        return 2
    print(json.dumps(report,sort_keys=True))
    return 0 if report["complete"] else 1

if __name__=="__main__":
    sys.exit(main())
