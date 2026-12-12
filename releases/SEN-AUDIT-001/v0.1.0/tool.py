# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Generate findings from declared controls and authorized local JSON observations."""
import argparse
import json
import math
from pathlib import Path
import re
import sys
from collections import Counter

CREDIT = "Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/NULLIFY"
IDENT = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")


def unique(fields):
    result={}
    for key,value in fields:
        if key in result:
            raise ValueError("duplicate JSON field")
        result[key]=value
    return result


def reject_constant(_):
    raise ValueError("non-finite JSON constant")


def load(path):
    cap=8*1024*1024
    if not path.is_file():
        raise ValueError("input must be a regular file")
    with path.open("rb") as f:
        data=f.read(cap+1)
    if len(data)>cap:
        raise ValueError("input exceeds 8 MiB")
    return json.loads(data.decode("utf-8-sig"),object_pairs_hook=unique,parse_constant=reject_constant)


def kind(value):
    if type(value) is bool:
        return "boolean"
    if type(value) is int or type(value) is float and math.isfinite(value):
        return "number"
    if type(value) is str:
        return "text"
    if value is None:
        return "null"
    return None


def evaluate(rules, observations):
    if not isinstance(rules,list) or not rules or not isinstance(observations,dict):
        raise ValueError("expected a nonempty rules list and observations object")
    for field,value in observations.items():
        if not IDENT.fullmatch(field) or kind(value) is None:
            raise ValueError("observations must use valid IDs and finite scalar values")
    seen=set()
    results=[]
    for n,rule in enumerate(rules,1):
        if not isinstance(rule,dict) or set(rule)!={"id","evidence","op","expected"}:
            raise ValueError(f"invalid rule shape at position {n}")
        rid,field,op,desired=(rule[k] for k in ("id","evidence","op","expected"))
        if (not isinstance(rid,str) or not IDENT.fullmatch(rid) or rid in seen
            or not isinstance(field,str) or not IDENT.fullmatch(field)):
            raise ValueError(f"invalid or duplicate rule ID at position {n}")
        seen.add(rid)
        dtype=kind(desired)
        if op not in ("eq","min","max") or dtype is None or (op!="eq" and dtype!="number"):
            raise ValueError(f"invalid operator or expected value for {rid}")
        if field not in observations:
            status="missing_evidence"
        else:
            actual=observations[field]
            if kind(actual)!=dtype:
                status="type_mismatch"
            else:
                matched=actual==desired if op=="eq" else actual>=desired if op=="min" else actual<=desired
                status="passed" if matched else "failed"
        results.append({"id":rid,"evidence":field,"status":status})
    counts=Counter(r["status"] for r in results)
    return {"schema":"sentinel.assessment-findings.v1","counts":dict(counts),
            "findings":sorted(results,key=lambda r:r["id"]),"passed":counts["passed"]==len(results)}


def main():
    print(CREDIT,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("rules",type=Path)
    p.add_argument("observations",type=Path)
    a=p.parse_args()
    try:
        report=evaluate(load(a.rules),load(a.observations))
    except (ValueError,OSError,RecursionError) as exc:
        print(f"assessment rejected: {exc}",file=sys.stderr)
        return 2
    print(json.dumps(report,sort_keys=True))
    return 0 if report["passed"] else 1

if __name__=="__main__":
    sys.exit(main())
