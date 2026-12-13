# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
# SENTINEL | Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC
"""Reconcile rollout evidence from declared local replica and digest exports."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import re
import sys

CREDIT="SENTINEL | Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC"
ID=re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,95}",re.ASCII)
DIGEST=re.compile(r"sha256:[0-9a-fA-F]{64}")
DIM=("scope","workload","container")
LIMIT=4*1024*1024


def fields(d, expected):
    if not isinstance(d,dict) or d.keys()!=expected:raise ValueError("unexpected or missing fields")


def opaque(x):
    if not isinstance(x,str) or not ID.fullmatch(x):raise ValueError("expected opaque rollout identity")
    return x


def digest(x):
    if not isinstance(x,str) or not DIGEST.fullmatch(x):raise ValueError("expected an exact SHA-256 image digest")
    return x.lower()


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


def reconcile(data):
    fields(data,{"schema","expected","observed"})
    if data["schema"]!="sentinel.rollout-evidence.v1":
        raise ValueError("unexpected export schema")
    e,o=data["expected"],data["observed"]
    if not isinstance(e,list) or not isinstance(o,list) or not 1<=len(e)<=5000 or len(o)>20000:
        raise ValueError("expected 1 to 5,000 targets and at most 20,000 observations")
    expected={}
    for r in e:
        fields(r,set(DIM)|{"expected_digest","expected_replicas"})
        k=tuple(opaque(r[d]) for d in DIM)
        n=r["expected_replicas"]
        if k in expected or type(n) is not int or not 0<=n<=20000:
            raise ValueError("invalid or repeated rollout target")
        expected[k]=(digest(r["expected_digest"]),n)
    actual=defaultdict(dict)
    for r in o:
        fields(r,set(DIM)|{"replica","digest","evidence"})
        k=tuple(opaque(r[d]) for d in DIM)
        replica=opaque(r["replica"])
        if replica in actual[k]:raise ValueError("repeated observed replica within a target")
        actual[k][replica]=(None if r["digest"] is None else digest(r["digest"]),opaque(r["evidence"]))
    rows=[]
    for k in sorted(expected.keys()|actual.keys()):
        target=expected.get(k); observed=actual[k]
        wrong=[]; unresolved=[]; matched=[]; unexpected=[]
        for replica,(sha,ref) in sorted(observed.items()):
            detail={"replica":replica,"digest":sha,"evidence":ref}
            if target is None:unexpected.append(detail)
            elif sha is None:unresolved.append(detail)
            elif sha!=target[0]:wrong.append(detail)
            else:matched.append(detail)
        missing=0 if target is None else max(target[1]-len(observed),0)
        excess=len(observed) if target is None else max(len(observed)-target[1],0)
        state=("unplanned_target" if target is None else
               "evidence_gap" if wrong or unresolved or missing or excess else "matches_declared_export")
        rows.append(dict(zip(DIM,k))|dict(state=state,expected_digest=target[0] if target else None,
                    expected_replicas=target[1] if target else None,observed_replicas=len(observed),
                    replica_shortfall=missing,replica_excess=excess,matched=matched,different_digest=wrong,
                    unknown_digest=unresolved,unplanned_replicas=unexpected))
    return {"schema":"sentinel.rollout-reconciliation.v1","targets":rows,
            "targets_with_evidence_gaps":sum(r["state"]=="evidence_gap" for r in rows),
            "unplanned_targets":sum(r["state"]=="unplanned_target" for r in rows)}


def main():
    p=argparse.ArgumentParser(description=__doc__,epilog=CREDIT);p.add_argument("input",type=Path);a=p.parse_args()
    try:
        d,h=read(a.input);r=reconcile(d);r["input_sha256"]=h
    except (OSError,ValueError,RecursionError) as exc:
        print(f"SENTINEL: {type(exc).__name__}: {exc}",file=sys.stderr);return 2
    print(CREDIT,file=sys.stderr);print(json.dumps(r,indent=2));return 0

if __name__=="__main__":raise SystemExit(main())
