# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Evaluate declared rules against recorded sandbox tool-policy decisions."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys

CREDIT="Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/NULLIFY"
ID=re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")


def valid_id(x):
    return isinstance(x,str) and ID.fullmatch(x) is not None


def unique(seq):
    result={}
    for k,v in seq:
        if k in result:
            raise ValueError("duplicate JSON field")
        result[k]=v
    return result


def load(path):
    cap=8*1024*1024
    if not path.is_file():
        raise ValueError("input must be a regular file")
    with path.open("rb") as f:
        raw=f.read(cap+1)
    if len(raw)>cap:
        raise ValueError("input exceeds 8 MiB")
    return json.loads(raw.decode("utf-8-sig"),object_pairs_hook=unique)


def evaluate(policy,trace):
    if not isinstance(policy,dict) or not all(valid_id(k) and v in ("always","approval","deny") for k,v in policy.items()):
        raise ValueError("expected capability policy with always, approval or deny")
    if not isinstance(trace,list) or not 1<=len(trace)<=50000:
        raise ValueError("expected 1–50,000 trace records")
    cases=set()
    observed=set()
    findings=[]
    for i,entry in enumerate(trace,1):
        if not isinstance(entry,dict) or set(entry)!={"case_id","capability","approved","decision","executed"}:
            raise ValueError(f"invalid trace row: {i}")
        case,cap=entry["case_id"],entry["capability"]
        approved,decision,ran=(entry[k] for k in ("approved","decision","executed"))
        if not valid_id(case) or case in cases or not valid_id(cap):
            raise ValueError(f"invalid or duplicate case identifier: {i}")
        if type(approved) is not bool or type(ran) is not bool or decision not in ("allow","deny"):
            raise ValueError(f"invalid decision fields: {i}")
        cases.add(case)
        observed.add(cap)
        mode=policy.get(cap,"deny")
        permitted=mode=="always" or mode=="approval" and approved
        reason=[]
        if (decision=="allow")!=permitted:
            reason.append("decision_mismatch")
        if ran and (decision=="deny" or not permitted):
            reason.append("unexpected_execution")
        findings.append(dict(case_id=case,expected="allow" if permitted else "deny",reasons=reason))
    counts=Counter(reason for finding in findings for reason in finding["reasons"])
    return {"schema":"sentinel.sandbox-tool-policy-audit.v1","cases":len(cases),
            "untested_capabilities":sorted(set(policy)-observed),"violations_by_reason":dict(counts),
            "findings":sorted(findings,key=lambda x:x["case_id"]),"passed":not counts}


def main():
    print(CREDIT,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("policy",type=Path);p.add_argument("trace",type=Path)
    a=p.parse_args()
    try:
        report=evaluate(load(a.policy),load(a.trace))
    except (OSError,ValueError,RecursionError) as e:
        print(f"trace rejected: {e}",file=sys.stderr)
        return 2
    print(json.dumps(report,sort_keys=True))
    return 0 if report["passed"] else 1

if __name__=="__main__":
    sys.exit(main())
