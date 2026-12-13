# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
# SENTINEL | Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC
"""Select defensive review tasks within an explicitly supplied analyst budget."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

CREDIT = "SENTINEL | Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC"
TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}",re.ASCII)
LIMIT = 512*1024


def unique(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise ValueError("duplicate JSON key")
        out[k]=v
    return out


def fields(value,keys):
    if not isinstance(value,dict) or value.keys()!=keys:
        raise ValueError("unexpected or missing fields")


def integer(v,l,h):
    if type(v) is not int or not l<=v<=h:
        raise ValueError(f"expected integer between {l} and {h}")
    return v


def select(data):
    fields(data,{"schema","budget_minutes","tasks"})
    if data["schema"]!="sentinel.review-budget.v1" or not isinstance(data["tasks"],list) or len(data["tasks"])>512:
        raise ValueError("expected review-budget schema and at most 512 tasks")
    cap=integer(data["budget_minutes"],0,10080); ids=set(); req=[]; opt=[]
    for row in data["tasks"]:
        fields(row,{"id","minutes","benefit","required"})
        k=row["id"]
        if not isinstance(k,str) or not TOKEN.fullmatch(k) or k in ids:
            raise ValueError("invalid or duplicate task ID")
        ids.add(k); integer(row["minutes"],1,10080); integer(row["benefit"],0,1000000)
        if type(row["required"]) is not bool:raise ValueError("required must be a boolean")
        (req if row["required"] else opt).append(row)
    req.sort(key=lambda r:r["id"]);opt.sort(key=lambda r:r["id"])
    fixed=sum(x["minutes"] for x in req)
    base={"schema":"sentinel.review-plan.v1","budget_minutes":cap,"required_minutes":fixed}
    if fixed>cap:
        return dict(base,status="required_over_budget",shortfall_minutes=fixed-cap,required_ids=[r["id"] for r in req],
                    selected=[],used_minutes=None,unused_minutes=None,benefit=None,
                    excluded=[{**r,"reason":"required_work_exceeds_budget"} for r in sorted(req+opt,key=lambda x:x["id"])])
    remaining=cap-fixed
    # Exact-minute dynamic programming; descending traversal uses each item at most once.
    points=[-1]*(remaining+1); points[0]=0
    picks=[0]*(remaining+1)
    for i,item in enumerate(opt):
        cost=item["minutes"]; gain=item["benefit"]
        for j in range(remaining,cost-1,-1):
            if points[j-cost]<0:continue
            score=points[j-cost]+gain
            if score>points[j]:
                points[j]=score
                picks[j]=picks[j-cost]|(1<<i)
    used=max(range(remaining+1),key=lambda j:(points[j],-j))
    chosen=[r for i,r in enumerate(opt) if picks[used]&(1<<i)]
    excluded=[{**r,"reason":"too_large_after_required" if r["minutes"]>remaining else "not_in_selected_portfolio"}
              for i,r in enumerate(opt) if not picks[used]&(1<<i)]
    return dict(base,status="within_budget",required_ids=[r["id"] for r in req],selected=sorted(req+chosen,key=lambda r:r["id"]),
                used_minutes=fixed+used,unused_minutes=remaining-used,benefit=sum(r["benefit"] for r in req)+points[used],
                excluded=excluded)


def read(path):
    if not path.is_file():raise ValueError("input must be a regular file")
    with path.open("rb") as f:b=f.read(LIMIT+1)
    if len(b)>LIMIT:raise ValueError("input exceeds 512 KiB")
    return json.loads(b.decode("utf-8"),object_pairs_hook=unique),hashlib.sha256(b).hexdigest()


def main():
    p=argparse.ArgumentParser(description=__doc__,epilog=CREDIT)
    p.add_argument("export",type=Path);a=p.parse_args()
    try:
        d,digest=read(a.export);out=select(d);out["input_sha256"]=digest
    except (ValueError,OSError,RecursionError) as e:
        print(f"SENTINEL: {type(e).__name__}: {e}",file=sys.stderr);return 2
    print(CREDIT,file=sys.stderr);print(json.dumps(out,indent=2))
    return 0

if __name__=="__main__":raise SystemExit(main())
