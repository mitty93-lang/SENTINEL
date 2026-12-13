# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
# SENTINEL | Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC
"""Assemble firmware lineage receipts without opening or executing firmware."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

CREDIT="SENTINEL | Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC"
SAFE=re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,95}",re.ASCII)
HASH=re.compile(r"[a-fA-F0-9]{64}")
LIMIT=4*1024*1024
FIELDS={"id","family","channel","version","sha256","evidence","predecessor"}


def token(value):
    if not isinstance(value,str) or not SAFE.fullmatch(value):raise ValueError("expected an opaque ID")
    return value


def sha(value):
    if not isinstance(value,str) or not HASH.fullmatch(value):raise ValueError("expected a SHA-256 digest")
    return value.lower()


def exact(d,keys):
    if not isinstance(d,dict) or d.keys()!=keys:raise ValueError("unexpected or missing fields")


def unique(pairs):
    result={}
    for k,v in pairs:
        if k in result:raise ValueError("duplicate JSON key")
        result[k]=v
    return result


def read(path):
    if not path.is_file():raise ValueError("expected a regular input file")
    with path.open("rb") as f:b=f.read(LIMIT+1)
    if len(b)>LIMIT:raise ValueError("input exceeds 4 MiB")
    return json.loads(b.decode("utf-8"),object_pairs_hook=unique),hashlib.sha256(b).hexdigest()


def receipt(data,target):
    exact(data,{"schema","releases","anchors"})
    if data["schema"]!="sentinel.firmware-lineage.v1" or not isinstance(data["releases"],list) or not 1<=len(data["releases"])<=10000 or not isinstance(data["anchors"],list) or len(data["anchors"])>1000:
        raise ValueError("expected bounded releases and trusted starting records")
    releases={}
    for row in data["releases"]:
        exact(row,FIELDS)
        mapped={k:token(row[k]) for k in ("id","family","channel","version","evidence")}
        mapped["sha256"]=sha(row["sha256"])
        if row["predecessor"] is None:mapped["predecessor"]=None
        else:
            exact(row["predecessor"],{"id","sha256"})
            mapped["predecessor"]={"id":token(row["predecessor"]["id"]),"sha256":sha(row["predecessor"]["sha256"])}
        if mapped["id"] in releases:raise ValueError("duplicate release ID")
        releases[mapped["id"]]=mapped
    anchors={}
    for item in data["anchors"]:
        exact(item,{"id","sha256","evidence"})
        k=token(item["id"]); entry=sha(item["sha256"]),token(item["evidence"])
        if k in anchors:raise ValueError("duplicate anchor ID")
        if k not in releases or releases[k]["sha256"]!=entry[0]:
            raise ValueError("anchor record does not match its declared digest")
        anchors[k]=entry
    k=token(target)
    if k not in releases:raise ValueError("target release was not supplied")
    chain=[]
    visited=set()
    anchor_evidence=None
    issue=None
    while True:
        if k in visited:
            issue={"kind":"cycle","release_id":k}
            break
        visited.add(k)
        row=releases[k];chain.append(row)
        p=row["predecessor"]
        if k in anchors:
            anchor_evidence=anchors[k][1]
            break
        if p is None:
            issue={"kind":"no_declared_anchor","release_id":k}
            break
        a=releases.get(p["id"])
        if a is None:
            issue={"kind":"missing_predecessor","release_id":k,"predecessor_id":p["id"]}
            break
        if (a["family"],a["channel"])!=(row["family"],row["channel"]):
            issue={"kind":"family_or_channel_mismatch","release_id":k,"predecessor_id":p["id"]}
            break
        if a["sha256"]!=p["sha256"]:
            issue={"kind":"predecessor_digest_mismatch","release_id":k,"predecessor_id":p["id"]}
            break
        k=p["id"]
    return {"schema":"sentinel.firmware-lineage-receipt.v1","target":target,
            "state":"matched_declared_anchor" if issue is None else "lineage_gap",
            "ordered_releases":list(reversed(chain)),"anchor_evidence":anchor_evidence,"issue":issue}


def main():
    p=argparse.ArgumentParser(description=__doc__,epilog=CREDIT)
    p.add_argument("records",type=Path);p.add_argument("--target",required=True);a=p.parse_args()
    try:
        d,digest=read(a.records); r=receipt(d,a.target);r["input_sha256"]=digest
    except (ValueError,OSError,RecursionError) as exc:
        print(f"SENTINEL: {type(exc).__name__}: {exc}",file=sys.stderr);return 2
    print(CREDIT,file=sys.stderr)
    print(json.dumps(r,indent=2));return 0

if __name__=="__main__":raise SystemExit(main())
