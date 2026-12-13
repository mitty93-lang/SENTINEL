# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
# SENTINEL | Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC
"""Build a bidirectional trace matrix from supplied requirement and test IDs."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import re
import sys

CREDIT = "SENTINEL | Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC"
TOKEN = re.compile(r"[A-Za-z][A-Za-z0-9_-]{0,79}", re.ASCII)
LIMIT = 4 * 1024 * 1024
OUTCOMES = {"pass", "fail", "not_run"}
FIELDS = ("requirement_id", "test_id", "outcome", "evidence_id", "link_state")


def unique(pairs):
    value={}
    for k,v in pairs:
        if k in value:raise ValueError("duplicate JSON key")
        value[k]=v
    return value


def fields(d,expected):
    if not isinstance(d,dict) or d.keys()!=expected:
        raise ValueError("unexpected or missing fields")


def token(x):
    if not isinstance(x,str) or not TOKEN.fullmatch(x):
        raise ValueError("invalid opaque ID")
    return x


def read(path):
    if not path.is_file():raise ValueError("expected regular input file")
    with path.open("rb") as f:raw=f.read(LIMIT+1)
    if len(raw)>LIMIT:raise ValueError("input exceeds 4 MiB")
    return json.loads(raw.decode("utf-8"),object_pairs_hook=unique),hashlib.sha256(raw).hexdigest()


def matrix(d):
    fields(d,{"schema","requirements","tests","links"})
    if d["schema"]!="sentinel.requirement-links.v1":raise ValueError("unexpected schema")
    requirements, tests, links=(d[k] for k in ("requirements","tests","links"))
    if any(not isinstance(x,list) for x in (requirements,tests,links)) or not 1<=len(requirements)<=5000 or len(tests)>10000 or len(links)>50000:
        raise ValueError("limit: 1–5,000 requirements, 10,000 tests and 50,000 links")
    by_req={token(r):[] for r in requirements}
    if len(by_req)!=len(requirements):raise ValueError("duplicate requirement ID")
    by_test={}
    for row in tests:
        fields(row,{"id","outcome","evidence_id"})
        t=token(row["id"]); outcome=token(row["outcome"]); evidence=row["evidence_id"]
        if t in by_test:raise ValueError("duplicate test ID")
        if outcome not in OUTCOMES:raise ValueError("unexpected test outcome")
        if outcome=="not_run":
            if evidence is not None:raise ValueError("not-run test must have null evidence")
        else:
            token(evidence)
        by_test[t]={"outcome":outcome,"evidence_id":evidence,"requirement_ids":[]}
    seen=set()
    for l in links:
        fields(l,{"requirement_id","test_id"})
        r,t=token(l["requirement_id"]),token(l["test_id"])
        if r not in by_req or t not in by_test:raise ValueError("link target not declared")
        if (r,t) in seen:raise ValueError("duplicate trace link")
        seen.add((r,t))
        by_req[r].append(t)
        by_test[t]["requirement_ids"].append(r)
    for arr in by_req.values():arr.sort()
    for t in by_test.values():t["requirement_ids"].sort()
    return {"schema":"sentinel.trace-matrix.v1","link_count":len(seen),
            "requirements":dict(sorted(by_req.items())),"tests":dict(sorted(by_test.items())),
            "requirements_without_tests":sorted(r for r,v in by_req.items() if not v),
            "tests_without_requirements":sorted(t for t,v in by_test.items() if not v["requirement_ids"])}


def csv_rows(m):
    for r, ids in m["requirements"].items():
        if not ids:yield (r,"","","","no_test")
        for t in ids:
            v=m["tests"][t]
            yield (r,t,v["outcome"],v["evidence_id"] or "","linked")
    for t in m["tests_without_requirements"]:
        v=m["tests"][t]
        yield ("",t,v["outcome"],v["evidence_id"] or "","no_requirement")


def main():
    p=argparse.ArgumentParser(description=__doc__,epilog=CREDIT)
    p.add_argument("export",type=Path);p.add_argument("--format",choices=("json","csv"),default="json")
    a=p.parse_args()
    try:
        d,digest=read(a.export); result=matrix(d); result["input_sha256"]=digest
    except (ValueError,OSError,RecursionError) as e:
        print(f"SENTINEL: {type(e).__name__}: {e}",file=sys.stderr);return 2
    print(CREDIT,file=sys.stderr)
    if a.format=="json":print(json.dumps(result,indent=2))
    else:
        w=csv.writer(sys.stdout,lineterminator="\n");w.writerow(FIELDS);w.writerows(csv_rows(result))
    return 0


if __name__=="__main__":raise SystemExit(main())
